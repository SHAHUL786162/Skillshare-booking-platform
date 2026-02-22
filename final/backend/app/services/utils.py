from bson import ObjectId

def is_valid_objectid(value):
    """Check if a value is a valid MongoDB ObjectId string."""
    try:
        ObjectId(value)
        return True
    except:
        return False

def serialize_doc(doc):
    """Convert MongoDB document to JSON-serializable dict."""
    doc["_id"] = str(doc["_id"])
    return doc
