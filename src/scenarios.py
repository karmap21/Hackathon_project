"""Stable IDs and display metadata for the VendorCredit demo."""
from datetime import date

WINDOW_START = date(2026, 5, 1)
WINDOW_END = date(2026, 10, 31)
AS_OF = WINDOW_END.isoformat()

SCENARIOS = (
    ("S01", "Somchai’s noodle stall", "Noodles", "Bang Rak"),
    ("S02", "Mali’s flower shop", "Flowers", "Phra Nakhon"),
    ("S03", "Noi’s juice kiosk", "Juice", "Pathum Wan"),
    ("S04", "Lek’s repair shop", "Repairs", "Dusit"),
    ("S05", "Pim’s fixed-price rice stall", "Rice", "Chatuchak"),
    ("S06", "Dao’s market bakery", "Bakery", "Din Daeng"),
    ("S08", "River tea shop", "Tea", "Khlong San"),
    ("S09", "Market catering stall", "Catering", "Huai Khwang"),
    ("S10", "Kanya’s som tam stall", "Som tam", "Bang Rak"),
)
SCENARIO_IDS = tuple(row[0] for row in SCENARIOS)
