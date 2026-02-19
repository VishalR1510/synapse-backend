"""
Economic Feasibility Engine — all cost/benefit calculations.
"""


def calculate_transport_cost(distance_km: float, quantity_tons: float) -> float:
    """Transport Cost = distance_km × ₹4/ton-km × quantity_tons"""
    return distance_km * 4.0 * quantity_tons


def calculate_handling_cost(quantity_tons: float) -> float:
    """Handling Cost = ₹500/ton flat rate"""
    return 500.0 * quantity_tons


def calculate_reuse_benefit(
    disposal_cost_avoided: float,
    quantity_tons: float,
    material_substitution_value: float = 800.0,
) -> float:
    """Reuse Benefit = disposal_cost_avoided + material_substitution_value"""
    return (disposal_cost_avoided * quantity_tons) + (material_substitution_value * quantity_tons)


def calculate_net_benefit(
    distance_km: float,
    quantity_tons: float,
    disposal_cost_avoided: float,
    material_substitution_value: float = 800.0,
) -> dict:
    """
    Full economic calculation.
    Returns dict with transport_cost, handling_cost, reuse_benefit, net_benefit.
    """
    transport = calculate_transport_cost(distance_km, quantity_tons)
    handling = calculate_handling_cost(quantity_tons)
    reuse = calculate_reuse_benefit(disposal_cost_avoided, quantity_tons, material_substitution_value)
    net = reuse - (transport + handling)

    return {
        "transport_cost": round(transport, 2),
        "handling_cost": round(handling, 2),
        "reuse_benefit": round(reuse, 2),
        "net_benefit": round(net, 2),
    }
