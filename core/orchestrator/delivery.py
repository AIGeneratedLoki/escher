class DeliveryRouter:
    def send_to_toast(self, user_id: str, message: str):
        # TODO: Connect to PyQt6 UI signals
        print(f"[TOAST -> {user_id}]: {message}")

    def send_to_chat(self, user_id: str, message: str):
        # TODO: Connect to PyQt6 UI signals
        print(f"[CHAT -> {user_id}]: {message}")