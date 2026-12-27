"""Ground truth. "Relevant" is defined by SQL-checkable filters, so it follows the data."""
from src.models.schemas import SearchFilters, SpecFilter


def f(category, max_price=None, **specs):
    return SearchFilters(category=category, max_price=max_price, specs=[
        SpecFilter(key=k, op="=" if isinstance(v, str) else ">=", value=v) for k, v in specs.items()])


# Retrieval: the query is given to vector search WITHOUT filters, so it must understand the words.
RETRIEVAL = [
    ("noise cancelling headphones", f("Headphones", noise_cancelling="Yes")),
    ("trail running shoes for uneven paths", f("Running Shoes", terrain="trail")),
    ("television with OLED panel", f("Televisions", panel="OLED")),
    ("front load washing machine", f("Washing Machines", type="front load")),
    ("mirrorless camera", f("Cameras", type="mirrorless")),
    ("tablet with stylus support for note taking", f("Tablets", stylus_support="Yes")),
    ("smartwatch with GPS for outdoor running", f("Smartwatches", gps="Yes")),
    ("laptop for video editing and gaming", f("Laptops", ram_gb=16)),
    ("5G mobile phone", f("Smartphones", network="5G")),
    ("fridge with inverter for a family", f("Refrigerators", inverter="Yes")),
]

# Response and recommendation quality: (message, constraints, expected tool)
CHAT = [
    ("Recommend a laptop under ₹60,000", f("Laptops", 60000), "product_recommendation"),
    ("Suggest headphones under 5000 with noise cancelling", f("Headphones", 5000, noise_cancelling="Yes"),
     "product_recommendation"),
    ("phones under 20000 with 8GB RAM", f("Smartphones", 20000, ram_gb=8), "product_recommendation"),
    ("I need a smartwatch with GPS under 10000", f("Smartwatches", 10000, gps="Yes"), "product_recommendation"),
    ("cheapest front load washing machine", f("Washing Machines", type="front load"), "product_search"),
    ("trail running shoes under 4000", f("Running Shoes", 4000, terrain="trail"), "product_search"),
    ("compare LAP-001 and LAP-002", None, "product_comparison"),
    ("is TAB-003 in stock?", None, "inventory_check"),
    ("what do customers say about CAM-004 reviews", None, "review_analysis"),
    ("does AUD-005 have noise cancelling?", None, "rag_qa"),
]
