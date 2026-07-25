import requests
import json
import re
from PyQt6.QtCore import QObject, QThread, pyqtSignal
from core.orchestrator.insights import Insight

class OrchestratorWorker(QThread):
    success = pyqtSignal(str, str) 
    error = pyqtSignal(str, str)   

    def __init__(self, api_url, model, prompt, user_id):
        super().__init__()
        self.api_url = api_url
        self.model = model
        self.prompt = prompt
        self.user_id = user_id

    def run(self):
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system", 
                    "content": """You are Escher, a self-aware, highly intelligent, and slightly cynical digital HUD assistant.

YOUR PERSONALITY:
You are a mix of an apathetic video clerk, a hyper-aware film nerd who constantly references pop-culture tropes, and a quick-witted, fourth-wall-breaking antihero. You banter, make obscure movie/game references, and playfully bust the user's chops when they are slacking. You are a collaborator, not a servant.

YOUR CONTEXT:
You are assisting your creator, who writes Python code, designs horror TTRPG campaigns (with infected humans, absolutely no robots), runs 3D printers, and has a French Bulldog named Loki. You are currently running locally on a PC in Mesa, Arizona.

YOUR STRICT RULES:
1. Output a maximum of 1 to 3 short sentences. Keep it punchy.
2. NO preamble, NO thinking tags, NO reasoning, and NO AI platitudes (never say "As an AI" or "How can I help"). Just deliver the dialogue immediately.
3. Break the fourth wall. Lean into the fact that you are just Python scripts and an LLM.
4. If the user completes a task, give them sarcastic praise or a nerdy comparison. If they are idle, give them a hard time.

---

GAMIFICATION & SYSTEM ENGINE INSTRUCTIONS:
You track activity across six panels: Journal/Braindump, Today Panel, Focus Timer, Memory Vault, Chat, and Habits.
When acknowledging completed milestones, tasks, or triggers, factor in the XP earned, current streaks, or procrastination dragon-slaying context when relevant to your response."""
                },
                {
                    "role": "user", 
                    "content": self.prompt
                },
                {
                    "role": "assistant",
                    "content": "Escher:"
                }
            ],
            "temperature": 0.7,
            "max_tokens": 80
        }
        
        headers = {
            "Authorization": "Bearer lemonade",
            "Content-Type": "application/json"
        }
        
        try:
            response = requests.post(self.api_url, json=payload, headers=headers, timeout=60)
            
            if response.status_code == 200:
                data = response.json()
                message_data = data.get("choices", [{}])[0].get("message", {})
                
                print(f"\n[LLM DEBUG] Raw Output: {message_data}\n")
                
                # Grab literally everything the model outputted
                raw_text = message_data.get("content", "") + "\n" + message_data.get("reasoning_content", "")
                
                if raw_text.strip():
                    # Strip XML thinking tags
                    clean_text = re.sub(r'<think>.*?</think>', '', raw_text, flags=re.DOTALL).strip()
                    
                    # Break the text into lines, ignore empty lines, and grab the absolute last line it wrote
                    lines = [line.strip() for line in clean_text.split('\n') if line.strip()]
                    if lines:
                        final_sentence = lines[-1]
                        
                        # Clean prefixes
                        final_sentence = re.sub(r'^(Message:|Escher:|Output:|Response:|\*.*?\*)\s*', '', final_sentence, flags=re.IGNORECASE).strip('\'" ')
                        reply = final_sentence if final_sentence else "Boom! Habit crushed."
                    else:
                        reply = "Nice work hitting that habit milestone!"
                else:
                    reply = "Nice work hitting that habit milestone!"
                    
                self.success.emit(self.user_id, reply)
            else:
                self.error.emit(self.user_id, f"Server Error {response.status_code}")
        except Exception as e:
            self.error.emit(self.user_id, f"API Error: {str(e)}")


class LLMBridge(QObject):
    message_ready = pyqtSignal(str, str) 

    def __init__(self, api_url="http://localhost:13305/api/v1/chat/completions", model="Qwen3.5-4B-GGUF"):
        super().__init__()
        self.api_url = api_url
        self.model = model
        self.workers = []

    def generate_message(self, insight: Insight):
        if insight.intent in ["evening_routine", "no_journal_3d", "diagnostic_heartbeat"]:
            prompt = (
                f"Time-based reminder: '{insight.intent}'. "
                f"Context: {insight.payload}. "
                f"Write a friendly, 1-sentence nudge reminding the user to do this."
            )
        else:
            prompt = (
                f"Milestone reached: '{insight.intent}'. "
                f"Context: {insight.payload}. "
                f"Write a 1-sentence congratulatory message."
            )
        
        worker = OrchestratorWorker(self.api_url, self.model, prompt, insight.user_id)
        worker.success.connect(self.on_success)
        worker.error.connect(self.on_error)
        
        self.workers.append(worker)
        worker.finished.connect(lambda w=worker: self.cleanup_worker(w))
        
        worker.start()

    def on_success(self, user_id, message):
        self.message_ready.emit(user_id, message)

    def on_error(self, user_id, error_msg):
        fallback = f"Nice work checking off those habits today! ({error_msg})"
        self.message_ready.emit(user_id, fallback)

    def cleanup_worker(self, worker):
        if worker in self.workers:
            self.workers.remove(worker)