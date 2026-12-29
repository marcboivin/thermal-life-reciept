"""Constants for Life Receit."""

DOMAIN = "life_receit"

CONF_COLUMNS = "columns"
DEFAULT_COLUMNS = 32
MIN_COLUMNS = 16
MAX_COLUMNS = 64

# The firmware rejects bodies above 2000 characters; stay below it.
MAX_CHUNK_CHARS = 1900

SERVICE_PRINT = "print"
ATTR_MESSAGE = "message"
ATTR_TITLE = "title"
ATTR_COLUMNS = "columns"
ATTR_ENTRY_ID = "entry_id"
