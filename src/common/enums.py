from enum import Enum

class ListingSource(str, Enum):
    EBAY= "ebay"
    SYNTHETIC= "synthetic"


class Condition(str, Enum):
    NEW = "new"
    USED = "used"
    LIKENEW = "like_new"
    REFURBISHED = "refurbished"
    FORPARTS = "for_parts" 
    UNKNOWN = "unknown"
