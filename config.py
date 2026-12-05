# इस फ़ाइल में आप आसानी से नई कैटेगरी, डिफ़ॉल्ट शहर या रेटिंग नियम बदल सकती हैं

DEFAULT_LOCATION = "Pratap Nagar, Jaipur"
DEFAULT_RADIUS_KM = 3

# मेंटर कोई नई कैटेगरी जोड़ने को कहें, तो बस नीचे इस डिक्शनरी में एक लाइन जोड़ दें:
CATEGORY_TAGS = {
    "Gyms & Fitness": ['"leisure"="fitness_centre"', '"sport"="fitness"'],
    "Jewellery Shops": ['"shop"="jewelry"'],
    "Restaurants & Cafes": ['"amenity"="restaurant"', '"amenity"="cafe"'],
    "Pharmacies": ['"amenity"="pharmacy"'],
    "Supermarkets": ['"shop"="supermarket"'],
    "Hospitals & Clinics": ['"amenity"="hospital"', '"amenity"="clinic"'],
}

OUTPUT_COLUMNS = [
    "Business Name",
    "Category",
    "Address",
    "Phone/Website",
    "Rating",
]
