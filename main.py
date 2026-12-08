from datetime import datetime
import math
import os
from typing import Dict, List, Optional
from backend.data_generator import get_initial_network_state
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

app = FastAPI(
    title="MedPulse AI — Medicine Supply Intelligence Platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory state store (persists during Cloud Run container lifecycle; resets via API)
STATE = get_initial_network_state()


class TransferApprovalRequest(BaseModel):
    proposal_id: str
    from_facility_id: str
    to_facility_id: str
    medicine_id: str
    quantity: int
    authorized_by: str = "Chief Pharmacist"


class DemandSpikeRequest(BaseModel):
    facility_id: str
    medicine_id: str
    multiplier: float = 2.0


def run_ai_supply_intelligence() -> Dict:
    """Core AI Intelligence Pipeline:
    1. Predictive Stockout Analysis
    2. Expiry Risk & Wastage Forecasting
    3. Smart Multi-Facility Redistribution Optimization
    4. Intelligent Procurement Planning
    5. Explainable AI Decision Briefs
    """
    today = datetime.now()
    facilities_map = {f["id"]: f for f in STATE["facilities"]}
    inventory = STATE["inventory"]

    stockout_predictions = []
    expiry_alerts = []
    facility_metrics = []

    # Step 1 & 2: Analyze every facility-medicine pair for stockout & expiry risks
    for item in inventory:
        fac = facilities_map[item["facility_id"]]
        daily_rate = max(item["daily_consumption_avg"], 0.1)
        days_remaining = round(item["current_stock"] / daily_rate, 1)

        # Risk classification
        if days_remaining <= 5.0:
            risk_level = "CRITICAL"
        elif days_remaining <= 10.0:
            risk_level = "WARNING"
        elif days_remaining >= 25.0:
            risk_level = "SURPLUS"
        else:
            risk_level = "OPTIMAL"

        # Calculate batch-level expiry waste risk
        at_risk_expiry_units = 0
        earliest_expiry_days = 999
        earliest_batch = None

        for batch in item["batches"]:
            exp_dt = datetime.strptime(batch["expiry_date"], "%Y-%m-%d")
            days_to_expiry = max((exp_dt - today).days, 0)
            if days_to_expiry < earliest_expiry_days:
                earliest_expiry_days = days_to_expiry
                earliest_batch = batch["batch_no"]

            # How many units can this facility realistically consume before expiry?
            consumable_before_expiry = math.floor(days_to_expiry * daily_rate)
            unusable_units = max(0, batch["qty"] - consumable_before_expiry)
            if days_to_expiry <= 45 and unusable_units > 0:
                at_risk_expiry_units += unusable_units

        metric_record = {
            **item,
            "facility_name": fac["name"],
            "days_remaining": days_remaining,
            "risk_level": risk_level,
            "earliest_expiry_days": earliest_expiry_days,
            "at_risk_expiry_units": at_risk_expiry_units,
            "safety_stock_target": math.ceil(
                daily_rate * 14
            ),  # 14-day safety buffer
        }
        facility_metrics.append(metric_record)

        if risk_level in ["CRITICAL", "WARNING"]:
            stockout_predictions.append({
                "facility_id": item["facility_id"],
                "facility_name": fac["name"],
                "medicine_id": item["medicine_id"],
                "medicine_name": item["medicine_name"],
                "current_stock": item["current_stock"],
                "daily_consumption": daily_rate,
                "days_until_stockout": days_remaining,
                "trend": item["consumption_trend"],
                "severity": risk_level,
                "explanation": (
                    f"{fac['name']} holds {item['current_stock']} units with a burn rate of "
                    f"{daily_rate} units/day ({item['consumption_trend']} demand velocity). "
                    f"Complete stockout projected in {days_remaining} days."
                ),
            })

        if at_risk_expiry_units > 0:
            expiry_alerts.append({
                "facility_id": item["facility_id"],
                "facility_name": fac["name"],
                "medicine_id": item["medicine_id"],
                "medicine_name": item["medicine_name"],
                "batch_no": earliest_batch,
                "days_to_expiry": earliest_expiry_days,
                "at_risk_units": at_risk_expiry_units,
                "potential_loss_usd": round(
                    at_risk_expiry_units * item["unit_cost"], 2
                ),
                "recommendation": (
                    f"Prioritize FEFO (First-Expired, First-Out) dispensing or transfer "
                    f"{at_risk_expiry_units} surplus units to high-demand facilities within 7 days."
                ),
            })

    # Step 3: Smart Resource Redistribution Matching
    redistribution_proposals = []
    # Track virtual stock adjustments so we don't over-allocate from one donor
    virtual_surplus = {
        (m["facility_id"], m["medicine_id"]): max(
            0, m["current_stock"] - m["safety_stock_target"]
        )
        for m in facility_metrics
    }

    for deficit in sorted(
        stockout_predictions, key=lambda x: x["days_until_stockout"]
    ):
        med_id = deficit["medicine_id"]
        target_fac_id = deficit["facility_id"]
        target_metric = next(
            m
            for m in facility_metrics
            if m["facility_id"] == target_fac_id and m["medicine_id"] == med_id
        )
        needed_units = max(
            1,
            target_metric["safety_stock_target"]
            - target_metric["current_stock"],
        )

        # Find candidate donor facilities with surplus of the same medicine
        candidates = [
            m
            for m in facility_metrics
            if m["medicine_id"] == med_id
            and m["facility_id"] != target_fac_id
            and virtual_surplus[(m["facility_id"], med_id)] > 0
        ]

        # Score candidates: prioritize facilities with expiry risk first, then shortest distance
        candidates.sort(
            key=lambda c: (
                -c["at_risk_expiry_units"],
                STATE["distances"].get((c["facility_id"], target_fac_id), 50.0),
            )
        )

        for donor in candidates:
            if needed_units <= 0:
                break
            available = virtual_surplus[(donor["facility_id"], med_id)]
            transfer_qty = min(needed_units, available)
            if transfer_qty <= 0:
                continue

            distance_km = STATE["distances"].get(
                (donor["facility_id"], target_fac_id), 15.0
            )
            est_transit_mins = round((distance_km / 40.0) * 60 + 15)
            saved_expiry_units = min(
                transfer_qty, donor["at_risk_expiry_units"]
            )
            value_saved = round(transfer_qty * donor["unit_cost"], 2)

            new_target_days = round(
                (target_metric["current_stock"] + transfer_qty)
                / target_metric["daily_consumption_avg"],
                1,
            )

            # AI Decision Intelligence Narrative
            expiry_clause = (
                f" Furthermore, {saved_expiry_units} of these units at {donor['facility_name']} "
                f"expire in {donor['earliest_expiry_days']} days and would otherwise go unused."
                if saved_expiry_units > 0
                else f" {donor['facility_name']} retains a safe 14-day buffer after transfer."
            )

            ai_reasoning = (
                f"SHORTAGE RISK: {target_metric['facility_name']} will exhaust {target_metric['medicine_name']} "
                f"in {target_metric['days_remaining']} days. "
                f"ACTION: Transfer {transfer_qty} units from {donor['facility_name']} ({distance_km} km away, "
                f"~{est_transit_mins} min transit).{expiry_clause} "
                f"IMPACT: Extends {target_metric['facility_name']} coverage from {target_metric['days_remaining']} days "
                f"to {new_target_days} days and prevents ${value_saved:,.2f} in wastage/emergency procurement."
            )

            redistribution_proposals.append({
                "proposal_id": f"PROP-{donor['facility_id']}-{target_fac_id}-{med_id}",
                "medicine_id": med_id,
                "medicine_name": target_metric["medicine_name"],
                "from_facility_id": donor["facility_id"],
                "from_facility_name": donor["facility_name"],
                "to_facility_id": target_fac_id,
                "to_facility_name": target_metric["facility_name"],
                "recommended_qty": transfer_qty,
                "distance_km": distance_km,
                "est_transit_mins": est_transit_mins,
                "prevents_expiry_units": saved_expiry_units,
                "financial_impact_usd": value_saved,
                "post_transfer_days_coverage": new_target_days,
                "ai_decision_explanation": ai_reasoning,
                "status": "PENDING_APPROVAL",
            })

            virtual_surplus[(donor["facility_id"], med_id)] -= transfer_qty
            needed_units -= transfer_qty

    # Step 4: Intelligent Procurement Planning (for deficits not covered by internal transfers)
    procurement_plan = []
    covered_by_transfer = {}
    for p in redistribution_proposals:
        key = (p["to_facility_id"], p["medicine_id"])
        covered_by_transfer[key] = (
            covered_by_transfer.get(key, 0) + p["recommended_qty"]
        )

    for m in facility_metrics:
        fac = facilities_map[m["facility_id"]]
        incoming = covered_by_transfer.get(
            (m["facility_id"], m["medicine_id"]), 0
        )
        effective_stock = m["current_stock"] + incoming
        effective_days = effective_stock / max(m["daily_consumption_avg"], 0.1)
        lead_time = fac["lead_time_days"]

        # Reorder point = (Lead time + 14 days safety buffer) * daily consumption
        target_30d_stock = math.ceil(
            m["daily_consumption_avg"] * (30 + lead_time)
        )
        if effective_days <= (lead_time + 7):
            order_qty = max(10, target_30d_stock - effective_stock)
            procurement_plan.append({
                "facility_id": m["facility_id"],
                "facility_name": fac["name"],
                "medicine_id": m["medicine_id"],
                "medicine_name": m["medicine_name"],
                "effective_days_left": round(effective_days, 1),
                "supplier_lead_time_days": lead_time,
                "recommended_order_qty": order_qty,
                "estimated_cost_usd": round(order_qty * m["unit_cost"], 2),
                "urgency": (
                    "IMMEDIATE" if effective_days <= lead_time else "SCHEDULED"
                ),
                "rationale": (
                    f"Post-redistribution coverage ({round(effective_days, 1)} days) falls near/below "
                    f"the {lead_time}-day supplier lead time. Order {order_qty} units to restore 30-day resilience."
                ),
            })

    # Step 5: Network KPIs
    total_units = sum(m["current_stock"] for m in facility_metrics)
    total_at_risk_expiry_val = sum(
        e["potential_loss_usd"] for e in expiry_alerts
    )
    total_preventable_loss = sum(
        p["financial_impact_usd"] for p in redistribution_proposals
    )

    return {
        "timestamp": today.strftime("%Y-%m-%d %H:%M:%S"),
        "kpis": {
            "total_network_units": total_units,
            "critical_shortage_alerts": len(stockout_predictions),
            "expiry_risk_alerts": len(expiry_alerts),
            "active_transfer_proposals": len(redistribution_proposals),
            "preventable_waste_usd": round(total_preventable_loss, 2),
            "total_expiry_exposure_usd": round(total_at_risk_expiry_val, 2),
        },
        "facilities": STATE["facilities"],
        "inventory_matrix": facility_metrics,
        "stockout_predictions": stockout_predictions,
        "expiry_alerts": expiry_alerts,
        "redistribution_proposals": redistribution_proposals,
        "procurement_plan": procurement_plan,
        "history": STATE["history"],
        "approved_transfers": STATE["approved_transfers"],
    }


@app.get("/api/dashboard")
def get_dashboard_data():
    return run_ai_supply_intelligence()


@app.post("/api/transfers/approve")
def approve_transfer(req: TransferApprovalRequest):
    """Executes an authorized stock transfer between two healthcare facilities."""
    donor = next(
        (
            i
            for i in STATE["inventory"]
            if i["facility_id"] == req.from_facility_id
            and i["medicine_id"] == req.medicine_id
        ),
        None,
    )
    recipient = next(
        (
            i
            for i in STATE["inventory"]
            if i["facility_id"] == req.to_facility_id
            and i["medicine_id"] == req.medicine_id
        ),
        None,
    )

    if not donor or not recipient:
        raise HTTPException(
            status_code=404, detail="Facility or medicine record not found."
        )
    if donor["current_stock"] < req.quantity:
        raise HTTPException(
            status_code=400, detail="Insufficient donor stock for transfer."
        )

    # Deduct using FEFO (First-Expired, First-Out)
    donor["batches"].sort(key=lambda b: b["expiry_date"])
    remaining_to_deduct = req.quantity
    transferred_batches = []

    for batch in donor["batches"]:
        if remaining_to_deduct <= 0:
            break
        take = min(batch["qty"], remaining_to_deduct)
        if take > 0:
            batch["qty"] -= take
            remaining_to_deduct -= take
            transferred_batches.append({
                "batch_no": batch["batch_no"],
                "qty": take,
                "expiry_date": batch["expiry_date"],
            })

    donor["batches"] = [b for b in donor["batches"] if b["qty"] > 0]
    donor["current_stock"] -= req.quantity

    # Add to recipient inventory
    recipient["current_stock"] += req.quantity
    recipient["batches"].extend(transferred_batches)

    log_entry = {
        "transfer_id": f"TRF-{len(STATE['approved_transfers']) + 1001}",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "medicine_name": donor["medicine_name"],
        "from_facility": req.from_facility_id,
        "to_facility": req.to_facility_id,
        "quantity": req.quantity,
        "authorized_by": req.authorized_by,
        "status": "DISPATCHED",
    }
    STATE["approved_transfers"].insert(0, log_entry)

    return {
        "message": "Transfer authorized and inventory updated.",
        "transfer": log_entry,
    }


@app.post("/api/simulate/spike")
def simulate_demand_spike(req: DemandSpikeRequest):
    """Simulates a sudden patient surge / outbreak at a facility to test AI adaptability."""
    record = next(
        (
            i
            for i in STATE["inventory"]
            if i["facility_id"] == req.facility_id
            and i["medicine_id"] == req.medicine_id
        ),
        None,
    )
    if not record:
        raise HTTPException(status_code=404, detail="Record not found.")

    record["daily_consumption_avg"] = round(
        record["daily_consumption_avg"] * req.multiplier, 2
    )
    record["consumption_trend"] = (
        f"+{int((req.multiplier - 1) * 100)}% (Surge)"
    )
    return {"message": "Demand surge simulated successfully."}


@app.post("/api/simulate/reset")
def reset_simulation():
    global STATE
    STATE = get_initial_network_state()
    return {"message": "Simulation reset to baseline state."}


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "medpulse-ai"}


# Serve frontend single-page application
frontend_path = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "frontend"
)
if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")


@app.get("/")
def serve_ui():
    index_file = os.path.join(frontend_path, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "MedPulse AI API is running. Visit /docs for Swagger UI."}
