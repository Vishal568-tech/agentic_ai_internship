"""Rule-based understanding of English shopping messages (used when no LLM is available)."""
import re
from dataclasses import dataclass, field

from src.database.catalog import CATEGORIES
from src.models.schemas import SearchFilters, SpecFilter

SYNONYMS = {
    "Laptops": r"laptops?|notebooks?", "Smartphones": r"smart ?phones?|phones?|mobiles?",
    "Headphones": r"head ?phones?|ear ?phones?|ear ?buds?|headsets?",
    "Smartwatches": r"smart ?watch(es)?|watch(es)?|fitness bands?", "Televisions": r"televisions?|tvs?",
    "Tablets": r"tablets?|tabs?", "Cameras": r"cameras?(?! (quality|resolution))(?<!best camera)|dslr|mirrorless",
    "Refrigerators": r"refrigerators?|fridges?", "Washing Machines": r"washing machines?|washers?",
    "Running Shoes": r"(running |walking )?shoes?|sneakers?",
}
CODE = re.compile(r"\b(LAP|PHN|AUD|WCH|TVS|TAB|CAM|REF|WSH|SHO)[- ]?(\d{3,4})\b", re.I)
NOT_MONEY = r"(?!\s*(?:\+|stars?\b|gb\b|tb\b|hours?\b|mah\b|mp\b|inch|kg\b|l\b|litres?\b|hz\b|days?\b|g\b|w\b))"
MONEY = r"(?:₹|rs\.?|inr)?\s*(\d+(?:,\d+)*(?:\.\d+)?)\s*(k\b|lakhs?\b|lacs?\b)?" + NOT_MONEY

# word -> (candidate spec keys, higher is better)
PRIORITIES = {
    "battery": (["battery_hours", "battery_mah", "battery_days"], True),
    "camera": (["camera_mp", "sensor_mp"], True),
    "light(est|weight| weight)?": (["weight_kg", "weight_g"], False),
    "ram|multitask": (["ram_gb"], True), "storage": (["storage_gb"], True),
    "screen|display size|biggest|largest": (["screen_inch", "capacity_l", "capacity_kg"], True),
    "capacity": (["capacity_l", "capacity_kg"], True), "sound|bass|speaker": (["speaker_w", "driver_mm"], True),
}
ORDINALS = {"first": 0, "1st": 0, "second": 1, "2nd": 1, "third": 2, "3rd": 2, "fourth": 3, "4th": 3}


@dataclass
class Parsed:
    text: str
    filters: SearchFilters = field(default_factory=SearchFilters)
    codes: list[str] = field(default_factory=list)
    ordinals: list[int] = field(default_factory=list)
    sort: str | None = None
    priority: str | None = None  # key of PRIORITIES


def _amount(number: str, suffix: str | None) -> float:
    value = float(number.replace(",", ""))
    suffix = (suffix or "").lower()
    return value * (1000 if suffix == "k" else 100_000 if suffix.startswith("la") else 1)


def priority_spec(priority: str, category: str | None) -> tuple[str, bool] | None:
    keys, higher = PRIORITIES[priority]
    if category is None:
        return None
    return next(((k, higher) for k in keys if k in CATEGORIES[category]["specs"]), None)


def parse(message: str, brands: list[str]) -> Parsed:
    text = message.lower()
    p = Parsed(text=message)
    f = p.filters
    p.codes = [f"{a.upper()}-{int(b):03d}" for a, b in CODE.findall(message)]
    text = CODE.sub(" ", text)

    for category, pattern in SYNONYMS.items():
        if re.search(rf"\b(?:{pattern})\b", text):
            f.category = category
            break
    for brand in brands:
        if re.search(rf"\b(?:not|no|except|without|excluding)\s+(?:from\s+)?{brand.lower()}\b", text):
            f.exclude_brands.append(brand)
        elif re.search(rf"\b{brand.lower()}\b", text):
            f.brands.append(brand)

    rating = re.search(r"(?:rating|rated)\s*(?:of\s*)?(?:above|over|at least|>=?)?\s*([1-5](?:\.\d)?)\b|"
                       r"\b([1-5](?:\.\d)?)\s*(?:\+\s*(?:stars?|rating)?|stars?\s*(?:and|or)\s*(?:above|more|higher))|"
                       r"(?:at least|above|over|minimum)\s*([1-5](?:\.\d)?)\s*stars?", text)
    if rating:
        f.min_rating = float(next(g for g in rating.groups() if g))
        text = text.replace(rating.group(0), " ")

    def spec(key, value, op="="):
        if f.category is None or key in CATEGORIES[f.category]["specs"]:
            f.specs.append(SpecFilter(key=key, op=op, value=value))

    if m := re.search(r"(\d+)\s*gb\s*(?:of\s*)?ram", text):
        spec("ram_gb", float(m[1]), ">=")
    if m := re.search(r"(\d+)\s*(gb|tb)\s*(?:of\s*)?(?:ssd|storage)", text):
        spec("storage_gb", float(m[1]) * (1024 if m[2] == "tb" else 1), ">=")
    if m := re.search(r"(\d+(?:\.\d)?)[\s-]*inch", text):
        spec("screen_inch", float(m[1]))
    if f.category in ("Refrigerators", "Washing Machines") and (m := re.search(r"\b([2-5])[\s-]*star", text)):
        spec("energy_stars", float(m[1]), ">=")
    for pattern, key, value in [
        (r"\b5g\b", "network", "5G"), (r"noise[\s-]*cancel|\banc\b", "noise_cancelling", "Yes"),
        (r"\bgps\b", "gps", "Yes"), (r"\boled\b", "panel", "OLED"), (r"\bqled\b", "panel", "QLED"),
        (r"front[\s-]*load", "type", "front load"), (r"top[\s-]*load", "type", "top load"),
        (r"\binverter\b", "inverter", "Yes"), (r"\btrail\b", "terrain", "trail"), (r"stylus", "stylus_support", "Yes"),
        (r"true wireless", "type", "true wireless"), (r"over[\s-]ear", "type", "over-ear"),
        (r"\bmirrorless\b", "type", "mirrorless"), (r"\bdslr\b", "type", "DSLR"),
    ]:
        if re.search(pattern, text):
            spec(key, value)
    if f.category == "Televisions" and re.search(r"\b4k\b", text):
        spec("resolution", "4K UHD")

    if m := re.search(rf"between\s+{MONEY}\s*(?:and|to|-)\s*{MONEY}", text):
        low_suffix = m[2] or m[4]
        f.min_price, f.max_price = sorted([_amount(m[1], low_suffix), _amount(m[3], m[4])])
    else:
        if m := re.search(rf"(?:under|below|less than|up ?to|within|max(?:imum)?(?: price)?|cheaper than|budget(?: of| is)?)\s+{MONEY}", text):
            f.max_price = _amount(m[1], m[2])
        if m := re.search(rf"(?:above|over|more than|at least|min(?:imum)?(?: price)?|starting(?: at| from)?)\s+{MONEY}", text):
            if _amount(m[1], m[2]) >= 100:
                f.min_price = _amount(m[1], m[2])

    if re.search(r"\bin[\s-]stock\b|\bavailable now\b", text):
        f.in_stock = True
    if re.search(r"\bcheapest\b|price:? low", text):
        p.sort = "price_asc"
    elif re.search(r"value for money|best value", text):
        p.sort = "value"
    elif re.search(r"(highest|best|top)[\s-]*rat", text):
        p.sort = "rating"
    p.priority = next((k for k in PRIORITIES if re.search(rf"\b(?:{k})", text)), None)
    p.ordinals = [i for word, i in ORDINALS.items() if re.search(rf"\b{word}\b", text)]
    return p
