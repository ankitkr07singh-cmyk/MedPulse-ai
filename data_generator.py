from datetime import datetime, timedelta
import random
from typing import Dict, List


def get_initial_network_state() -> Dict:
    """Generates simulated multi-facility hospital supply chain data."""
    today = datetime.now()

    facilities = [
        {
            "id": "FAC-A",
            "name": "Facility A — City General Hospital",
            "location": "North District",
            "lat": 29.9457,
            "lon": 78.1642,
            "lead_time_days": 5,
        },
        {
            "id": "FAC-B",
            "name": "Facility B — Metro Medical Center",
            "location": "Central Hub",
            "lat": 29.9200,
            "lon": 78.1300,
            "lead_time_days": 4,
        },
        {
            "id": "FAC-C",
            "name": "Facility C — Sub-District Trauma Care",
            "location": "South Zone",
            "lat": 29.8950,
            "lon": 78.1100,
            "lead_time_days": 7,
        },
    ]

    # Distance matrix in kilometers
    distances = {
        ("FAC-A", "FAC-B"): 12.4,
        ("FAC-B", "FAC-A"): 12.4,
        ("FAC-B", "FAC-C"): 18.2,
        ("FAC-C", "FAC-B"): 18.2,
        ("FAC-A", "FAC-C"): 29.5,
        ("FAC-C", "FAC-A"): 29.5,
    }

    # Inventory records combining the exact problem statement scenario + critical medicines
    inventory = [
        # --- Medicine X (Exact Scenario: Fac A critical, Fac B surplus + near-expiry) ---
        {
            "record_id": "INV-101",
            "facility_id": "FAC-A",
            "medicine_id": "MED-X",
            "medicine_name": "Medicine X (Ceftriaxone 1g IV)",
            "category": "Essential Antibiotic",
            "current_stock": 5,
            "daily_consumption_avg": 1.25,  # Runs out in exactly 4.0 days
            "consumption_trend": "+18%",
            "unit_cost": 14.50,
            "batches": [
                {
                    "batch_no": "B-901",
                    "qty": 5,
                    "expiry_date": (today + timedelta(days=90)).strftime("%Y-%m-%d"),
                }
            ],
        },
        {
            "record_id": "INV-102",
            "facility_id": "FAC-B",
            "medicine_id": "MED-X",
            "medicine_name": "Medicine X (Ceftriaxone 1g IV)",
            "category": "Essential Antibiotic",
            "current_stock": 100,
            "daily_consumption_avg": 2.0,  # 50 days of stock; batch expires in 22 days!
            "consumption_trend": "-5%",
            "unit_cost": 14.50,
            "batches": [
                {
                    "batch_no": "B-404",
                    "qty": 65,
                    "expiry_date": (today + timedelta(days=22)).strftime("%Y-%m-%d"),
                },
                {
                    "batch_no": "B-512",
                    "qty": 35,
                    "expiry_date": (today + timedelta(days=140)).strftime("%Y-%m-%d"),
                },
            ],
        },
        {
            "record_id": "INV-103",
            "facility_id": "FAC-C",
            "medicine_id": "MED-X",
            "medicine_name": "Medicine X (Ceftriaxone 1g IV)",
            "category": "Essential Antibiotic",
            "current_stock": 20,
            "daily_consumption_avg": 1.8,
            "consumption_trend": "0%",
            "unit_cost": 14.50,
            "batches": [
                {
                    "batch_no": "B-610",
                    "qty": 20,
                    "expiry_date": (today + timedelta(days=110)).strftime("%Y-%m-%d"),
                }
            ],
        },
        # --- Medicine Y (Exact Scenario: Fac A surplus, Fac B low) ---
        {
            "record_id": "INV-201",
            "facility_id": "FAC-A",
            "medicine_id": "MED-Y",
            "medicine_name": "Medicine Y (Epinephrine 1mg/mL)",
            "category": "Emergency Resuscitation",
            "current_stock": 80,
            "daily_consumption_avg": 1.5,
            "consumption_trend": "-2%",
            "unit_cost": 22.00,
            "batches": [
                {
                    "batch_no": "E-112",
                    "qty": 50,
                    "expiry_date": (today + timedelta(days=28)).strftime("%Y-%m-%d"),
                },
                {
                    "batch_no": "E-190",
                    "qty": 30,
                    "expiry_date": (today + timedelta(days=180)).strftime("%Y-%m-%d"),
                },
            ],
        },
        {
            "record_id": "INV-202",
            "facility_id": "FAC-B",
            "medicine_id": "MED-Y",
            "medicine_name": "Medicine Y (Epinephrine 1mg/mL)",
            "category": "Emergency Resuscitation",
            "current_stock": 10,
            "daily_consumption_avg": 3.2,  # Runs out in 3.1 days
            "consumption_trend": "+24%",
            "unit_cost": 22.00,
            "batches": [
                {
                    "batch_no": "E-098",
                    "qty": 10,
                    "expiry_date": (today + timedelta(days=95)).strftime("%Y-%m-%d"),
                }
            ],
        },
        {
            "record_id": "INV-203",
            "facility_id": "FAC-C",
            "medicine_id": "MED-Y",
            "medicine_name": "Medicine Y (Epinephrine 1mg/mL)",
            "category": "Emergency Resuscitation",
            "current_stock": 15,
            "daily_consumption_avg": 1.5,
            "consumption_trend": "+4%",
            "unit_cost": 22.00,
            "batches": [
                {
                    "batch_no": "E-145",
                    "qty": 15,
                    "expiry_date": (today + timedelta(days=120)).strftime("%Y-%m-%d"),
                }
            ],
        },
        # --- Medicine Z (Exact Scenario: Fac C high surplus, Fac A & B moderate/low) ---
        {
            "record_id": "INV-301",
            "facility_id": "FAC-A",
            "medicine_id": "MED-Z",
            "medicine_name": "Medicine Z (Insulin Glargine 100U)",
            "category": "Cold-Chain Chronic Care",
            "current_stock": 20,
            "daily_consumption_avg": 2.5,
            "consumption_trend": "+8%",
            "unit_cost": 35.00,
            "batches": [
                {
                    "batch_no": "I-301",
                    "qty": 20,
                    "expiry_date": (today + timedelta(days=75)).strftime("%Y-%m-%d"),
                }
            ],
        },
        {
            "record_id": "INV-302",
            "facility_id": "FAC-B",
            "medicine_id": "MED-Z",
            "medicine_name": "Medicine Z (Insulin Glargine 100U)",
            "category": "Cold-Chain Chronic Care",
            "current_stock": 15,
            "daily_consumption_avg": 3.5,  # Runs out in 4.3 days
            "consumption_trend": "+15%",
            "unit_cost": 35.00,
            "batches": [
                {
                    "batch_no": "I-309",
                    "qty": 15,
                    "expiry_date": (today + timedelta(days=85)).strftime("%Y-%m-%d"),
                }
            ],
        },
        {
            "record_id": "INV-303",
            "facility_id": "FAC-C",
            "medicine_id": "MED-Z",
            "medicine_name": "Medicine Z (Insulin Glargine 100U)",
            "category": "Cold-Chain Chronic Care",
            "current_stock": 120,
            "daily_consumption_avg": 2.2,
            "consumption_trend": "-8%",
            "unit_cost": 35.00,
            "batches": [
                {
                    "batch_no": "I-210",
                    "qty": 70,
                    "expiry_date": (today + timedelta(days=25)).strftime("%Y-%m-%d"),
                },
                {
                    "batch_no": "I-401",
                    "qty": 50,
                    "expiry_date": (today + timedelta(days=160)).strftime("%Y-%m-%d"),
                },
            ],
        },
        # --- Medicine W (Network-wide deficit -> triggers Intelligent Procurement) ---
        {
            "record_id": "INV-401",
            "facility_id": "FAC-A",
            "medicine_id": "MED-W",
            "medicine_name": "Remdesivir 100mg Lyophilized",
            "category": "Antiviral Critical",
            "current_stock": 8,
            "daily_consumption_avg": 2.8,
            "consumption_trend": "+42%",
            "unit_cost": 68.00,
            "batches": [
                {
                    "batch_no": "R-881",
                    "qty": 8,
                    "expiry_date": (today + timedelta(days=150)).strftime("%Y-%m-%d"),
                }
            ],
        },
        {
            "record_id": "INV-402",
            "facility_id": "FAC-B",
            "medicine_id": "MED-W",
            "medicine_name": "Remdesivir 100mg Lyophilized",
            "category": "Antiviral Critical",
            "current_stock": 12,
            "daily_consumption_avg": 3.0,
            "consumption_trend": "+35%",
            "unit_cost": 68.00,
            "batches": [
                {
                    "batch_no": "R-884",
                    "qty": 12,
                    "expiry_date": (today + timedelta(days=145)).strftime("%Y-%m-%d"),
                }
            ],
        },
        {
            "record_id": "INV-403",
            "facility_id": "FAC-C",
            "medicine_id": "MED-W",
            "medicine_name": "Remdesivir 100mg Lyophilized",
            "category": "Antiviral Critical",
            "current_stock": 6,
            "daily_consumption_avg": 2.0,
            "consumption_trend": "+30%",
            "unit_cost": 68.00,
            "batches": [
                {
                    "batch_no": "R-890",
                    "qty": 6,
                    "expiry_date": (today + timedelta(days=130)).strftime("%Y-%m-%d"),
                }
            ],
        },
    ]

    # 14-day historical consumption series for charts
    dates = [(today - timedelta(days=i)).strftime("%b %d") for i in range(13, -1, -1)]
    history = {
        "labels": dates,
        "FAC-A_MED-X": [1, 1, 2, 1, 1, 1, 2, 1, 1, 2, 1, 1, 2, 2],
        "FAC-B_MED-X": [2, 3, 2, 2, 2, 1, 2, 2, 2, 2, 1, 2, 2, 2],
        "FAC-C_MED-X": [2, 2, 1, 2, 2, 2, 1, 2, 2, 2, 2, 1, 2, 2],
    }

    return {
        "facilities": facilities,
        "distances": distances,
        "inventory": inventory,
        "history": history,
        "approved_transfers": [],
    }
