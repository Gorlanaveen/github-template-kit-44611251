import os
import random
from datetime import datetime, timedelta
import pandas as pd

def generate_trips_csv(output_path: str = "data/trips.csv", n_rows: int = 320) -> None:
    random.seed(42)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    zones = [
        "Central Station",
        "Tech Park",
        "Airport",
        "Downtown",
        "Suburb North",
        "Harbor View",
    ]
    base_date = datetime(2026, 11, 1, 0, 0, 0)
    rows = []

    for i in range(1, n_rows + 1):
        trip_id = f"TRP-{1000 + i}"
        day_offset = random.randint(0, 6)

        # Create realistic peak hours (8-10 AM, 5-8 PM)
        hour_weights = [
            1, 1, 1, 1, 2, 3, 5, 8, 12, 11, 7, 6,
            6, 6, 7, 8, 10, 13, 14, 11, 8, 6, 4, 2,
        ]
        hour = random.choices(range(24), weights=hour_weights, k=1)[0]
        minute = random.randint(0, 59)
        start_dt = base_date + timedelta(days=day_offset, hours=hour, minutes=minute)

        pickup = random.choice(zones)
        drop = random.choice([z for z in zones if z != pickup])

        distance_km = round(random.uniform(2.0, 24.0), 2)
        base_rate = random.uniform(14.0, 22.0)
        if pickup == "Airport" or hour in (8, 9, 17, 18, 19):
            base_rate *= 1.25
        fare = round(distance_km * base_rate + random.uniform(20.0, 50.0), 2)

        cancelled = "Yes" if random.random() < (0.22 if hour in (8, 18, 19) else 0.10) else "No"
        if cancelled == "Yes":
            fare = 0.0
            rating = None
        else:
            rating = random.choices([1, 2, 3, 4, 5], weights=[5, 8, 15, 32, 40], k=1)[0]

        rows.append(
            {
                "trip_id": trip_id,
                "pickup_zone": pickup,
                "drop_zone": drop,
                "start_time": start_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "distance_km": distance_km,
                "fare": fare,
                "rating": rating,
                "cancelled": cancelled,
            }
        )

    # Plant mandatory test edge cases & outliers:
    # 1. Zero-distance outlier
    rows[0].update({"distance_km": 0.0, "fare": 120.0, "cancelled": "No", "rating": 2})
    rows[1].update({"distance_km": 0.0, "fare": 0.0, "cancelled": "Yes", "rating": None})

    # 2. Extreme fare-per-km outliers (> 3x median)
    rows[2].update({"distance_km": 2.0, "fare": 450.0, "cancelled": "No", "rating": 1})
    rows[3].update({"distance_km": 1.5, "fare": 380.0, "cancelled": "No", "rating": 2})

    # 3. Edge case: Cancelled trip WITH a fare (cancellation fee)
    rows[4].update(
        {
            "pickup_zone": "Airport",
            "drop_zone": "Downtown",
            "start_time": "2026-11-02 18:45:00",
            "distance_km": 12.0,
            "fare": 150.0,
            "rating": None,
            "cancelled": "Yes",
        }
    )

    # 4. Edge case: Trip starting just before midnight (crosses midnight)
    rows[5].update(
        {
            "pickup_zone": "Downtown",
            "drop_zone": "Suburb North",
            "start_time": "2026-11-03 23:52:00",
            "distance_km": 18.5,
            "fare": 340.0,
            "rating": 5,
            "cancelled": "No",
        }
    )

    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False)
    print(f"Generated {len(df)} rows at {output_path}")


if __name__ == "__main__":
    generate_trips_csv()