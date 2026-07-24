class RewardEngine(QObject):
    xp_added = pyqtSignal(int, int, str)
    stats_updated = pyqtSignal(dict)
    message_updated = pyqtSignal(str)
    loot_conflict_triggered = pyqtSignal(str, int) 

    # The 1-20 Progression Curve
    LEVEL_THRESHOLDS = [
        0, 1000, 3000, 6000, 10000, 16000, 23000, 31000, 40000, 50000,
        65000, 80000, 95000, 110000, 130000, 155000, 180000, 205000, 225000, 250000
    ]

    def __init__(self):
        super().__init__()
        self.state = load_profile()
        self.ai_workers = []

    def handle_action(self, action_type, value=0):
        from datetime import date
        today = str(date.today())
        
        # Add safety check if upgrading from old save file
        if "caps" not in self.state:
            self.hard_reset()
            return
            
        caps = self.state["caps"]
        
        # --- ANTI-SPAM LOGIC ---
        if action_type == "journal_entry":
            if caps["last_journal_date"] != today:
                caps["last_journal_date"] = today
                self.add_xp(45)
                self.message_updated.emit("Journal encrypted. +45 XP.")
                
        elif action_type == "braindump":
            if caps["last_braindump_date"] != today:
                caps["last_braindump_date"] = today
                self.add_xp(20)
                self.message_updated.emit("Cognitive load purged. +20 XP.")
                
        elif action_type == "vault_add":
            if caps["last_vault_date"] != today:
                caps["last_vault_date"] = today
                caps["vault_adds_today"] = 0
                
            if caps["vault_adds_today"] < 3:
                caps["vault_adds_today"] += 1
                self.add_xp(10)
                self.message_updated.emit("Data secured in vault. +10 XP.")
                
        elif action_type == "pomodoro_complete":
            self.add_xp(30)
            self.message_updated.emit("Focus cycle complete. +30 XP.")
            if random.random() < 0.05: # 5% RNG Drop
                self.roll_loot("item") 

        self._commit_state()

    def add_xp(self, amount):
        current_level = self.state["player"]["level"]
        if current_level >= 20: 
            return # Max level cap
        
        self.state["player"]["current_xp"] += amount
        self.state["player"]["total_xp"] += amount
        
        next_level_req = self.LEVEL_THRESHOLDS[current_level]
        
        # Level Up Check
        if self.state["player"]["current_xp"] >= next_level_req:
            self.state["player"]["level"] += 1
            self.state["player"]["current_xp"] -= next_level_req
            self.message_updated.emit(f"SYSTEM OVERRIDE: LEVEL {self.state['player']['level']} REACHED.")
            self.roll_loot("weapon") 
            
        self.xp_added.emit(self.state["player"]["current_xp"], next_level_req, 'life')

    def roll_loot(self, drop_type="weapon"):
        pool_key = f"pool_{drop_type}s"
        available_loot = self.state["equipment"][pool_key]
        
        if not available_loot: 
            self.message_updated.emit("Loot pool depleted.")
            return 
        
        drop = random.choice(available_loot)
        self.loot_conflict_triggered.emit(drop, self.state["player"]["level"])

    def resolve_loot_choice(self, new_item, drop_type, action="equip"):
        pool_key = f"pool_{drop_type}s"
        equip_key = f"equipped_{drop_type}"
        
        if action == "equip":
            current_equipped = self.state["equipment"].get(equip_key)
            if current_equipped:
                self.state["equipment"][pool_key].append(current_equipped)
            
            self.state["equipment"][pool_key].remove(new_item)
            self.state["equipment"][equip_key] = new_item
            self.message_updated.emit(f"HARDWARE SLOTTED: {new_item.upper()}")
            
        elif action == "trash":
            self.message_updated.emit("HARDWARE RECYCLED.")
            
        self._commit_state()

    def hard_reset(self):
        from data.state_manager import DEFAULT_STATE
        self.state = DEFAULT_STATE.copy()
        self._commit_state()
        self.message_updated.emit("SYSTEM PURGED. STARTING FRESH.")

    def _commit_state(self):
        save_profile(self.state)
        self.stats_updated.emit(self.state)