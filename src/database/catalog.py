"""Category definitions for synthetic data.

Every product gets a hidden "tier" from 0 (budget) to 1 (premium). Price and
specifications both follow the tier, so expensive items tend to be better, with noise
so that real trade-offs exist.

Spec kinds:
  ("num", low, high, step, unit)  number that grows with tier
  ("inv", low, high, step, unit)  number that shrinks with tier (weight: lighter is premium)
  ("pick", [options])             text option ordered from basic to premium
"""

CATEGORIES = {
    "Laptops": {
        "code": "LAP", "price": (24990, 184990), "brands": ["Novatek", "Aerion", "Voltix", "Zenbyte", "Orbix"],
        "about": "Portable computers for study, work and gaming",
        "specs": {
            "processor": ("pick", ["4-core entry CPU", "6-core mid-range CPU", "8-core performance CPU", "12-core high-end CPU"]),
            "ram_gb": ("pick", [8, 8, 16, 16, 32], "GB"),
            "storage_gb": ("pick", [256, 512, 512, 1024, 2048], "GB SSD"),
            "screen_inch": ("pick", [15.6, 15.6, 14.0, 14.0, 16.0], "inch"),
            "battery_hours": ("num", 5, 18, 0.5, "hours"),
            "weight_kg": ("inv", 1.1, 2.4, 0.05, "kg"),
        },
        "uses": ["students and online classes", "office work and travel", "programming and multitasking", "video editing and gaming"],
    },
    "Smartphones": {
        "code": "PHN", "price": (7999, 129999), "brands": ["Lumora", "Aerion", "Kyvo", "Orbix", "Pulsar"],
        "about": "Mobile phones across budget to flagship segments",
        "specs": {
            "ram_gb": ("pick", [4, 6, 8, 12, 16], "GB"),
            "storage_gb": ("pick", [64, 128, 128, 256, 512], "GB"),
            "battery_mah": ("num", 4200, 6500, 100, "mAh"),
            "camera_mp": ("pick", [13, 50, 50, 64, 200], "MP"),
            "refresh_hz": ("pick", [60, 90, 120, 120, 144], "Hz"),
            "network": ("pick", ["4G", "5G", "5G", "5G"]),
        },
        "uses": ["everyday calling and apps", "social media and photography", "mobile gaming", "long days away from a charger"],
    },
    "Headphones": {
        "code": "AUD", "price": (699, 29990), "brands": ["Sonara", "Bassline", "Kyvo", "Voltix", "Pulsar"],
        "about": "Wireless and wired audio gear",
        "specs": {
            "type": ("pick", ["in-ear", "true wireless", "on-ear", "over-ear"]),
            "battery_hours": ("num", 8, 60, 1, "hours"),
            "noise_cancelling": ("pick", ["No", "No", "Yes", "Yes"]),
            "driver_mm": ("num", 6, 42, 1, "mm"),
            "water_resistance": ("pick", ["None", "IPX4", "IPX4", "IPX5"]),
        },
        "uses": ["commuting", "gym workouts", "work calls", "relaxed music listening"],
    },
    "Smartwatches": {
        "code": "WCH", "price": (1499, 44990), "brands": ["Pulsar", "Kyvo", "Lumora", "Stridex", "Orbix"],
        "about": "Wearables for fitness and notifications",
        "specs": {
            "display": ("pick", ["LCD", "IPS LCD", "AMOLED", "LTPO AMOLED"]),
            "battery_days": ("num", 2, 16, 1, "days"),
            "gps": ("pick", ["No", "No", "Yes", "Yes"]),
            "water_resistance": ("pick", ["IP67", "IP68", "5 ATM", "10 ATM"]),
            "weight_g": ("inv", 28, 60, 1, "g"),
        },
        "uses": ["step and sleep tracking", "outdoor running", "swimming", "office notifications"],
    },
    "Televisions": {
        "code": "TVS", "price": (9990, 189990), "brands": ["Vistara", "Lumora", "Novatek", "Zenbyte", "Sonara"],
        "about": "Smart televisions for home entertainment",
        "specs": {
            "screen_inch": ("pick", [32, 43, 50, 55, 65], "inch"),
            "resolution": ("pick", ["HD Ready", "Full HD", "4K UHD", "4K UHD", "4K UHD"]),
            "panel": ("pick", ["LED", "LED", "QLED", "Mini LED", "OLED"]),
            "refresh_hz": ("pick", [60, 60, 60, 120, 144], "Hz"),
            "speaker_w": ("num", 16, 60, 2, "W"),
        },
        "uses": ["a small bedroom", "family movie nights", "live sports", "console gaming"],
    },
    "Tablets": {
        "code": "TAB", "price": (8999, 99990), "brands": ["Aerion", "Lumora", "Novatek", "Kyvo", "Zenbyte"],
        "about": "Touchscreen tablets for media and notes",
        "specs": {
            "ram_gb": ("pick", [4, 6, 8, 8, 12], "GB"),
            "storage_gb": ("pick", [64, 128, 128, 256, 512], "GB"),
            "screen_inch": ("pick", [8.7, 10.4, 11.0, 11.0, 12.9], "inch"),
            "battery_mah": ("num", 5100, 11000, 100, "mAh"),
            "stylus_support": ("pick", ["No", "No", "Yes", "Yes"]),
        },
        "uses": ["children's learning", "reading and streaming", "digital note taking", "sketching and design"],
    },
    "Cameras": {
        "code": "CAM", "price": (14990, 224990), "brands": ["Optiq", "Vistara", "Zenbyte", "Orbix", "Novatek"],
        "about": "Digital cameras for photos and video",
        "specs": {
            "type": ("pick", ["compact", "bridge", "DSLR", "mirrorless"]),
            "sensor_mp": ("num", 16, 45, 1, "MP"),
            "video": ("pick", ["1080p", "4K30", "4K60", "6K"]),
            "stabilisation": ("pick", ["No", "No", "Yes", "Yes"]),
            "weight_g": ("inv", 320, 780, 10, "g"),
        },
        "uses": ["family holidays", "vlogging", "wildlife photography", "learning photography"],
    },
    "Refrigerators": {
        "code": "REF", "price": (11990, 119990), "brands": ["Frostel", "Hearthly", "Vistara", "Voltix", "Novatek"],
        "about": "Refrigerators for homes of all sizes",
        "specs": {
            "capacity_l": ("num", 180, 650, 10, "L"),
            "type": ("pick", ["single door", "double door", "double door", "side by side"]),
            "energy_stars": ("pick", [2, 3, 3, 4, 5], "stars"),
            "inverter": ("pick", ["No", "Yes", "Yes", "Yes"]),
        },
        "uses": ["a single person or couple", "a small family", "a large family", "bulk weekly storage"],
    },
    "Washing Machines": {
        "code": "WSH", "price": (8990, 64990), "brands": ["Frostel", "Hearthly", "Vistara", "Voltix", "Zenbyte"],
        "about": "Semi-automatic and fully automatic washers",
        "specs": {
            "capacity_kg": ("num", 6, 11, 0.5, "kg"),
            "type": ("pick", ["semi-automatic", "top load", "top load", "front load"]),
            "spin_rpm": ("num", 700, 1400, 100, "rpm"),
            "energy_stars": ("pick", [3, 3, 4, 5, 5], "stars"),
        },
        "uses": ["bachelors and couples", "a family of four", "heavy bedding", "low water use"],
    },
    "Running Shoes": {
        "code": "SHO", "price": (999, 14999), "brands": ["Stridex", "Trailon", "Aerion", "Pacer", "Kinet"],
        "about": "Footwear for running and walking",
        "specs": {
            "terrain": ("pick", ["road", "road", "trail", "road"]),
            "cushioning": ("pick", ["light", "medium", "high", "maximum"]),
            "weight_g": ("inv", 190, 340, 5, "g"),
            "upper": ("pick", ["synthetic", "mesh", "engineered mesh", "woven knit"]),
        },
        "uses": ["daily walking", "beginner jogging", "half marathon training", "uneven paths"],
    },
}
