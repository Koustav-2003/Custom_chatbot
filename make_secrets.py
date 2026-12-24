import getpass
import secrets
import bcrypt
password = getpass.getpass("Choose an app password: ")
if len(password) < 12 or len(password.encode()) > 72:
    raise SystemExit("Use at least 12 characters and at most 72 UTF-8 bytes.")
if password != getpass.getpass("Confirm password: "):
    raise SystemExit("Passwords do not match.")
print("\nPut these lines in your .env file:")
print("APP_PASSWORD_HASH=" + bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode())
print("BACKEND_TOKEN=" + secrets.token_urlsafe(48))
