# Millionaire Makers Drawing Platform (Python 3 port)
# Copy to configuration.py and fill in.

# Basic auth credentials for the moderator backend (both required)
BASIC_AUTH_USERNAME = ''
BASIC_AUTH_PASSWORD = ''

# Secret for Flask sessions. Generate one: python3 -c "import secrets; print(secrets.token_hex(32))"
SECRET_KEY = ''

# Reddit application credentials used for oAuth
REDDIT_CLIENT_ID = ''
REDDIT_CLIENT_SECRET = ''
REDDIT_REDIRECT_URI = 'http://127.0.0.1:65010/authorize_callback'

# User agent value submitted to Reddit
# Should be unique for each client
REDDIT_USER_AGENT = 'MillionaireMakers Drawing Service v2. \n See /r/millionairemakers \n Contact /u/minlite for concerns.'

# Dropbox application credentials used for uploading files
DROPBOX_ACCESS_TOKEN = ''

# When enabled, limits moderation to one user
LIMIT_MODERATION = False
# Username allowed to moderate drawings (used with LIMIT_MODERATION set to True)
MODERATOR_USERNAME = ''

# Winner block
# Each block ~ 10 minutes
WINNER_BLOCK = 3
# Number of confirmation blocks
# Each block ~ 10 minutes
CONFIRMATION_BLOCKS = 3

# Esplora-compatible block API (blockstream.info or mempool.space/api)
BLOCK_API_URL = 'https://blockstream.info/api'
# Seconds between polls / retries
POLL_INTERVAL = 30

# Web server host
WEB_SERVER_HOST = '127.0.0.1'
# Web server port
WEB_SERVER_PORT = 65010

# Public read-only log page
PUBLIC_LOG_HOST = '0.0.0.0'
PUBLIC_LOG_PORT = 8080

# Debug mode
DEBUG = False
# Log file name
LOG_FILE_NAME = 'webserver.log'
# Log cache lifetime in seconds
LOG_CACHE_LIFETIME = 30
