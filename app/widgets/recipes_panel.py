import os
import json
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from PyQt6.QtWidgets import (QWidget, QDialog, QLineEdit, QPushButton, 
                             QLabel, QVBoxLayout, QHBoxLayout, QListWidget, 
                             QTextEdit, QListWidgetItem, QInputDialog, QMessageBox)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QPixmap, QPainter

class RecipeScraperWorker(QThread):
    success = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, url):
        super().__init__()
        self.url = url
        self.api_url = "http://" + "127.0.0.1:1234/v1/chat/completions" 

    def run(self):
        try:
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
            res = requests.get(self.url, headers=headers, timeout=10)
            soup = BeautifulSoup(res.text, 'html.parser')

            # ==========================================
            # PLAN A: DIRECT PYTHON EXTRACTION (INSTANT)
            # ==========================================
            json_scripts = soup.find_all('script', type='application/ld+json')
            for script in json_scripts:
                try:
                    data = json.loads(script.string)
                    if isinstance(data, dict) and '@graph' in data:
                        data = data['@graph']
                    if isinstance(data, dict):
                        data = [data]
                        
                    for item in data:
                        if isinstance(item, dict) and item.get('@type') in ['Recipe', ['Recipe']]:
                            title = item.get('name', 'Unknown Recipe')
                            
                            ing_raw = item.get('recipeIngredient', [])
                            ingredients = "\n".join(ing_raw) if isinstance(ing_raw, list) else str(ing_raw)
                            
                            inst_raw = item.get('recipeInstructions', [])
                            instructions = ""
                            if isinstance(inst_raw, list):
                                for step in inst_raw:
                                    if isinstance(step, dict) and 'text' in step:
                                        instructions += step['text'] + "\n\n"
                                    elif isinstance(step, str):
                                        instructions += step + "\n\n"
                            else:
                                instructions = str(inst_raw)
                                
                            tags_raw = item.get('keywords', "")
                            if isinstance(tags_raw, str):
                                tags = [t.strip().lower() for t in tags_raw.split(',') if t.strip()]
                            elif isinstance(tags_raw, list):
                                tags = [t.strip().lower() for t in tags_raw if isinstance(t, str)]
                            else:
                                tags = []
                            
                            if ingredients and instructions:
                                recipe_data = {
                                    "title": title,
                                    "tags": tags,
                                    "ingredients": ingredients.strip(),
                                    "instructions": instructions.strip()
                                }
                                self.success.emit(recipe_data)
                                return 
                except Exception:
                    continue 

            # ==========================================
            # PLAN B: FALLBACK TO LOCAL LLM (SLOWER)
            # ==========================================
            for element in soup(["nav", "footer", "header", "aside", "script", "style", "meta"]):
                element.decompose()
            text_content = soup.get_text(separator='\n', strip=True)
            text_content = text_content[:6000]

            if len(text_content.strip()) < 10:
                self.error.emit("Could not read any text from this website.")
                return

            prompt = f"""Extract the recipe from this text. Return ONLY a valid JSON object. Do not include markdown formatting or conversational text.
Use this exact schema:
{{
  "title": "String",
  "tags": ["array", "of", "lowercase", "strings"],
  "ingredients": "String with \\n for line breaks",
  "instructions": "String with \\n for line breaks"
}}

Raw Text:
{text_content}"""

            payload = {
                "model": "gemma-4-e4b",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.1,
                "max_tokens": 800
            }

            llm_res = requests.post(self.api_url, json=payload, timeout=120)
            
            if llm_res.status_code == 200:
                llm_text = llm_res.json()["choices"][0]["message"]["content"].strip()
                llm_text = llm_text.replace("`" * 3 + "json", "").replace("`" * 3, "").strip()

                recipe_data = json.loads(llm_text)
                
                if not recipe_data.get("title") or not recipe_data.get("ingredients"):
                    self.error.emit("The AI read the page but found incomplete recipe data.")
                    return
                    
                self.success.emit(recipe_data)
            else:
                self.error.emit(f"LLM Server Error: {llm_res.status_code}")
                
        except json.JSONDecodeError:
            self.error.emit("The LLM failed to format the recipe as valid JSON.")
        except Exception as e:
            self.error.emit(f"Scraper Error: {str(e)}")


class RecipeWindow(QDialog):
    def __init__(self, assets_dir, data_dir, font_family, parent=None):
        super().__init__(parent)
        self.assets_dir = assets_dir
        self.data_dir = data_dir
        self.recipes_file = os.path.join(self.data_dir, "recipes.json")
        self.font_family = font_family
        self.is_edit_mode = False
        self.current_item = None
        
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        
        self.setFixedSize(1152, 720) 
        self.bg_image_path = os.path.join(self.assets_dir, "mem_food_bg.png")
        
        self.init_ui()
        self.load_recipes()

    def paintEvent(self, event):
        if os.path.exists(self.bg_image_path):
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            pixmap = QPixmap(self.bg_image_path)
            painter.drawPixmap(self.rect(), pixmap.scaled(self.size(), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def init_ui(self):
        self.search_input = QLineEdit(self)
        self.search_input.setGeometry(360, 58, 576, 50)
        self.search_input.setStyleSheet(f"""
            background: transparent; 
            color: #00ffcc; 
            font-family: {self.font_family}; 
            font-size: 20px; 
            border: none;
        """)
        self.search_input.setPlaceholderText("Search recipes, tags, or ingredients...")
        self.search_input.textChanged.connect(self.filter_recipes)

        self.recipe_list = QListWidget(self)
        # --- SHRUNK WIDTH FROM 288 to 240 ---
        self.recipe_list.setGeometry(43, 144, 240, 504)
        self.recipe_list.setWordWrap(True)
        self.recipe_list.setSpacing(4) 
        self.recipe_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.recipe_list.setStyleSheet(f"""
            background: transparent; 
            color: #ffffff; 
            font-family: {self.font_family}; 
            font-size: 15px; 
            border: none;
        """)
        self.recipe_list.itemClicked.connect(self.display_recipe)

        self.recipe_display = QTextEdit(self)
        self.recipe_display.setGeometry(360, 144, 720, 504)
        self.recipe_display.setStyleSheet(f"""
            background: transparent; 
            color: #ffffff; 
            font-family: {self.font_family}; 
            border: none;
        """)
        self.recipe_display.setReadOnly(True)

        self.edit_title = QLineEdit(self)
        self.edit_title.setGeometry(360, 144, 720, 50)
        self.edit_title.setStyleSheet(f"""
            background: rgba(0, 255, 204, 0.1); 
            color: #00ffcc; 
            font-family: {self.font_family}; 
            font-size: 23px; 
            border: 1px solid #00ffcc;
        """)
        self.edit_title.hide()

        self.edit_tags = QLineEdit(self)
        self.edit_tags.setGeometry(360, 209, 720, 43)
        self.edit_tags.setStyleSheet(f"""
            background: rgba(0, 255, 204, 0.1); 
            color: #888888; 
            font-family: {self.font_family}; 
            font-size: 17px; 
            border: 1px solid #00ffcc;
        """)
        self.edit_tags.hide()

        self.edit_ingredients = QTextEdit(self)
        self.edit_ingredients.setGeometry(360, 266, 720, 144)
        self.edit_ingredients.setStyleSheet(f"""
            background: rgba(0, 255, 204, 0.1); 
            color: #ffffff; 
            font-family: {self.font_family}; 
            font-size: 19px; 
            border: 1px solid #00ffcc;
        """)
        self.edit_ingredients.hide()

        self.edit_instructions = QTextEdit(self)
        self.edit_instructions.setGeometry(360, 425, 720, 223)
        self.edit_instructions.setStyleSheet(f"""
            background: rgba(0, 255, 204, 0.1); 
            color: #ffffff; 
            font-family: {self.font_family}; 
            font-size: 19px; 
            border: 1px solid #00ffcc;
        """)
        self.edit_instructions.hide()

        self.edit_btn = QPushButton(self)
        self.edit_btn.setGeometry(58, 58, 115, 43)
        self.edit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.edit_btn.setStyleSheet(f"""
            QPushButton {{ 
                border-image: url('{self.assets_dir}/food_card_edit_norm.png') 0 0 0 0 stretch stretch; 
                background: transparent; 
                border: none; 
            }}
            QPushButton:pressed, QPushButton:checked {{ 
                border-image: url('{self.assets_dir}/food_card_edit_press.png') 0 0 0 0 stretch stretch; 
            }}
        """)
        self.edit_btn.setCheckable(True)
        self.edit_btn.clicked.connect(self.toggle_edit_mode)
        
        self.delete_btn = QPushButton("DELETE", self)
        self.delete_btn.setGeometry(965, 662, 115, 36) 
        self.delete_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.delete_btn.setStyleSheet(f"""
            background: rgba(255, 51, 51, 0.1); 
            color: #ff3333; 
            border: 1px solid #ff3333; 
            font-family: {self.font_family}; 
            font-size: 16px; 
            font-weight: bold; 
            border-radius: 4px;
        """)
        self.delete_btn.clicked.connect(self.delete_recipe)
        self.delete_btn.hide()

        self.import_btn = QPushButton(self)
        self.import_btn.setGeometry(79, 662, 216, 36)
        self.import_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.import_btn.setStyleSheet(f"""
            QPushButton {{ 
                border-image: url('{self.assets_dir}/bt_mem_upload_norm.png') 0 0 0 0 stretch stretch; 
                background: transparent; 
                border: none; 
            }}
            QPushButton:pressed, QPushButton:hover {{ 
                border-image: url('{self.assets_dir}/bt_mem_upload_press.png') 0 0 0 0 stretch stretch; 
            }}
        """)
        self.import_btn.clicked.connect(self.prompt_url_import)

        self.close_btn = QPushButton("X", self)
        self.close_btn.setGeometry(1080, 29, 43, 43)
        self.close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_btn.setStyleSheet(f"""
            QPushButton {{ 
                background: transparent; 
                color: #ff3333; 
                font-family: {self.font_family}; 
                font-size: 26px; 
                font-weight: bold; 
                border: none; 
            }} 
            QPushButton:hover {{ 
                color: #ffaaaa; 
            }}
        """)
        self.close_btn.clicked.connect(self.close)

    def load_recipes(self):
        self.recipe_list.clear()
        if not os.path.exists(self.recipes_file): return
            
        try:
            with open(self.recipes_file, 'r') as f:
                recipes_data = json.load(f)
                
            valid_recipes = []
            for recipe in recipes_data:
                if isinstance(recipe, list) and len(recipe) > 0:
                    recipe = recipe[0]
                if not isinstance(recipe, dict):
                    continue
                    
                valid_recipes.append(recipe)
                item = QListWidgetItem(recipe.get("title", "Untitled Recipe"))
                item.setData(Qt.ItemDataRole.UserRole, recipe)
                self.recipe_list.addItem(item)
                
            if len(valid_recipes) != len(recipes_data):
                with open(self.recipes_file, 'w') as f:
                    json.dump(valid_recipes, f, indent=4)
                    
        except Exception as e:
            print(f"JSON Error: {e}")

    def filter_recipes(self, text):
        search_term = text.lower().strip()
        for i in range(self.recipe_list.count()):
            item = self.recipe_list.item(i)
            recipe = item.data(Qt.ItemDataRole.UserRole)
            if not recipe: continue
                
            title = recipe.get("title", "").lower()
            tags = [t.lower() for t in recipe.get("tags", [])]
            ingredients = recipe.get("ingredients", "").lower()
            
            if not search_term or search_term in title or any(search_term in tag for tag in tags) or search_term in ingredients:
                item.setHidden(False)
            else:
                item.setHidden(True)

    def display_recipe(self, item):
        if self.is_edit_mode:
            self.edit_btn.setChecked(False)
            self.toggle_edit_mode()

        self.current_item = item
        self.delete_btn.show() 
        
        recipe = item.data(Qt.ItemDataRole.UserRole)
        if not recipe: return
            
        title = recipe.get("title", "Untitled").upper()
        tags = ", ".join(recipe.get("tags", []))
        ingredients = recipe.get("ingredients", "").replace("\n", "<br>")
        instructions = recipe.get("instructions", "").replace("\n", "<br><br>")
        
        html_content = f"""
        <h2 style='color: #00ffcc; margin-bottom: 2px; font-size: 31px;'>{title}</h2>
        <p style='color: #888888; font-style: italic; font-size: 16px; margin-top: 0px;'>TAGS: {tags.upper()}</p>
        <br><h3 style='color: #00d2ff; margin-bottom: 5px; font-size: 23px;'>INGREDIENTS</h3>
        <p style='font-size: 19px; line-height: 1.5;'>{ingredients}</p>
        <br><h3 style='color: #00d2ff; margin-bottom: 5px; font-size: 23px;'>INSTRUCTIONS</h3>
        <p style='font-size: 19px; line-height: 1.5;'>{instructions}</p>
        """
        self.recipe_display.setHtml(html_content)

    def toggle_edit_mode(self):
        if not self.current_item:
            self.edit_btn.setChecked(False)
            return

        self.is_edit_mode = not self.is_edit_mode
        recipe = self.current_item.data(Qt.ItemDataRole.UserRole)

        if self.is_edit_mode:
            self.recipe_display.hide()
            self.edit_title.setText(recipe.get("title", ""))
            self.edit_tags.setText(", ".join(recipe.get("tags", [])))
            self.edit_ingredients.setPlainText(recipe.get("ingredients", ""))
            self.edit_instructions.setPlainText(recipe.get("instructions", ""))
            self.edit_title.show()
            self.edit_tags.show()
            self.edit_ingredients.show()
            self.edit_instructions.show()
        else:
            recipe["title"] = self.edit_title.text().strip()
            raw_tags = self.edit_tags.text().split(',')
            recipe["tags"] = [t.strip().lower() for t in raw_tags if t.strip()]
            recipe["ingredients"] = self.edit_ingredients.toPlainText().strip()
            recipe["instructions"] = self.edit_instructions.toPlainText().strip()

            self.current_item.setText(recipe["title"])
            self.current_item.setData(Qt.ItemDataRole.UserRole, recipe)
            self.save_all_recipes()

            self.edit_title.hide()
            self.edit_tags.hide()
            self.edit_ingredients.hide()
            self.edit_instructions.hide()
            self.recipe_display.show()
            self.display_recipe(self.current_item)

    def delete_recipe(self):
        if not self.current_item: return
        
        msg = QMessageBox(self)
        msg.setWindowTitle("Confirm Deletion")
        msg.setText(f"Are you sure you want to completely erase '{self.current_item.text()}'?")
        msg.setStyleSheet(f"""
            background-color: #111111; 
            color: #ff3333; 
            font-family: {self.font_family}; 
            font-size: 19px; 
            border: 1px solid #ff3333;
        """)
        msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if msg.exec() == QMessageBox.StandardButton.Yes:
            row = self.recipe_list.row(self.current_item)
            self.recipe_list.takeItem(row)
            
            self.save_all_recipes()
            
            self.recipe_display.setHtml(f"<h3 style='color:#00ffcc; font-family: {self.font_family};'>Select a recipe to view details...</h3>")
            self.current_item = None
            self.delete_btn.hide()
            
            if self.is_edit_mode:
                self.edit_btn.setChecked(False)
                self.edit_title.hide()
                self.edit_tags.hide()
                self.edit_ingredients.hide()
                self.edit_instructions.hide()
                self.recipe_display.show()
                self.is_edit_mode = False

    def save_all_recipes(self):
        updated_data = []
        for i in range(self.recipe_list.count()):
            item = self.recipe_list.item(i)
            updated_data.append(item.data(Qt.ItemDataRole.UserRole))
            
        try:
            with open(self.recipes_file, 'w') as f:
                json.dump(updated_data, f, indent=4)
        except Exception as e:
            print(f"Failed to save recipes: {e}")

    def prompt_url_import(self):
        url, ok = QInputDialog.getText(self, "Import Recipe", "Paste recipe URL here:")
        if ok and url:
            self.recipe_display.setHtml(f"<h3 style='color:#ffff00; font-family: {self.font_family};'>Scraping URL...<br>This may take a moment.</h3>")
            
            self.worker = RecipeScraperWorker(url)
            self.worker.success.connect(self.handle_import_success)
            self.worker.error.connect(self.handle_import_error)
            self.worker.start()

    def handle_import_success(self, recipe_data):
        if isinstance(recipe_data, list) and len(recipe_data) > 0:
            recipe_data = recipe_data[0]
            
        if not isinstance(recipe_data, dict):
            self.handle_import_error("Data extraction failed.")
            return

        recipe_data["id"] = datetime.now().strftime("%Y%m%d%H%M%S")
        
        try:
            with open(self.recipes_file, 'r') as f:
                existing_data = json.load(f)
                
            existing_data.append(recipe_data)
            
            with open(self.recipes_file, 'w') as f:
                json.dump(existing_data, f, indent=4)
                
            self.load_recipes() 
            self.recipe_display.setHtml(f"<h3 style='color:#00ffcc; font-family: {self.font_family};'>Recipe successfully imported! Select it on the left to view.</h3>")
            
        except Exception as e:
            self.handle_import_error(f"Failed to save to JSON: {str(e)}")

    def handle_import_error(self, error_msg):
        self.recipe_display.setHtml(f"<h3 style='color:#ff3333; font-family: {self.font_family};'>IMPORT FAILED</h3><p style='color:#ffffff;'>{error_msg}</p>")