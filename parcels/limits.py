"""The largest parcel values we accept.

Keeping to these means a value that loads can also be saved. The serializers and the database
columns share the text and dollar limits.
"""

PARCEL_NUMBER_MAX_LENGTH = 50
ADDRESS_MAX_LENGTH = 255
CITY_MAX_LENGTH = 100
STATE_MAX_LENGTH = 50
ZIP_CODE_MAX_LENGTH = 20
OWNER_NAME_MAX_LENGTH = 255
PROPERTY_CLASS_MAX_LENGTH = 50

DOLLARS_MAX_DIGITS = 14
DOLLARS_DECIMAL_PLACES = 2

# The deepest nesting accepted in geometry. A real MultiPolygon is about 6 levels.
MAX_JSON_DEPTH = 20

# The largest number the positive integer column `ParcelSnapshot.source_record_id` holds.
# Checked on search results and before fetching a parcel.
MAX_PARCEL_ID = 2_147_483_647
