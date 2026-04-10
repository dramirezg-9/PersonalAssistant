import imaplib
import os
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

host = os.getenv('IMAP_HOST', '127.0.0.1')
port = int(os.getenv('IMAP_PORT', 1143))
user = os.getenv('IMAP_USER')
password = os.getenv('IMAP_PASSWORD')
starttls = os.getenv('IMAP_STARTTLS', 'true').lower() == 'true'

client = imaplib.IMAP4(host, port)
if starttls:
    client.starttls()
client.login(user, password)
client.select('INBOX')
client.store('1:*', '-FLAGS', '\\Seen')
print('Done — all messages marked as unseen.')
client.logout()
