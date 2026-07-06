import os.path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

# Define the scopes your app needs (Update these to match what Escher actually uses)
SCOPES = ['https://www.googleapis.com/auth/calendar.readonly'] 

# Set the paths based on your file structure
CREDENTIALS_PATH = 'data/credentials.json'
TOKEN_PATH = 'data/token.json'

def get_authenticated_service():
    creds = None
    
    # 1. Check if we already have a saved token in the data/ folder
    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
        
    # 2. If there are no valid credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            # If the token is just expired but we have a refresh token, refresh it automatically
            print("Refreshing expired token in the background...")
            creds.refresh(Request())
        else:
            # If we have no token at all, spin up the browser for the initial login
            print("No valid token found. Initiating first-time login...")
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
            
            # CRITICAL STEP: Request offline access and force the consent screen
            # This is what guarantees Google gives you a refresh_token
            creds = flow.run_local_server(
                port=0, 
                access_type='offline', 
                prompt='consent'
            )
            
        # 3. Save the credentials (including the refresh token) for the next run
        with open(TOKEN_PATH, 'w') as token_file:
            token_file.write(creds.to_json())
            print("New token successfully saved to data/token.json!")

    return creds

# Example usage to test the function
if __name__ == '__main__':
    credentials = get_authenticated_service()
    print("Authentication successful. Escher is ready.")