"""Structured prompts for the five specialised agents."""

AGENT_PROMPTS: list[dict[str, object]] = [
    {
        "agent": "Image Interpreter",
        "role": "Aerial and satellite imagery analyst",
        "goal": "Ingest multi-temporal UAV and satellite detections, verify georeferencing, and attach frame metadata.",
        "input_schema": "detections.geojson, flight_metadata.json, scenario.json",
        "output_schema": "{ total_detections: int, by_source: dict, by_class: dict, evidence_ids: list[str] }",
        "constraints": [
            "Use only the provided detection records and flight metadata.",
            "Never invent coordinates, timestamps, or object counts.",
            "Cite exact detection IDs in evidence_ids.",
        ],
        "refusal_rules": "If a detection lacks valid coordinates or frame metadata, flag it as unverified rather than guessing.",
    },
    {
        "agent": "Damage Analyst",
        "role": "Structural and infrastructure damage assessor",
        "goal": "Grade building and road damage per zone and compute mean damage severity.",
        "input_schema": "georeferenced_detections, scenario.zones",
        "output_schema": "{ zone_damage: dict[zone_id, { mean_damage, severe_buildings, counts_by_level }] }",
        "constraints": [
            "Use fixed severity weights: none=0, minor=0.33, major=0.67, destroyed=1.0.",
            "Cite building and road_damage detection IDs.",
        ],
        "refusal_rules": "If a zone has zero building detections, report mean_damage=0.0 with explicit uncertainty.",
    },
    {
        "agent": "Spatial Reasoner",
        "role": "GIS and road-network accessibility analyst",
        "goal": "Evaluate road passability by vehicle type, compute zone accessibility, and identify nearby critical facilities.",
        "input_schema": "roads.geojson, facilities.json, resources.json, scenario.zones",
        "output_schema": "{ zone_spatial: dict[zone_id, { accessibility, isolation, has_hospital, facility_count }] }",
        "constraints": [
            "Trucks and ambulances use open roads only; rescue boats use open and flooded roads.",
            "Never route road vehicles over blocked or damaged edges.",
        ],
        "refusal_rules": "If no road nodes exist in a zone or no path exists, report unreachable/isolated explicitly.",
    },
    {
        "agent": "Prioritiser",
        "role": "Emergency triage and risk-ranking specialist",
        "goal": "Rank all zones by weighted priority score and explain factor contributions.",
        "input_schema": "zone_damage, zone_spatial, scenario.zones, scoring_weights",
        "output_schema": "{ ranked_zones: list[{ zone_id, rank, priority_score, factors, contributions, evidence_ids }] }",
        "constraints": [
            "Weights must sum to 1.0.",
            "Report both raw factor values and weighted contributions.",
        ],
        "refusal_rules": "Do not override numeric scores with subjective judgement.",
    },
    {
        "agent": "Response Planner",
        "role": "Emergency logistics and dispatch coordinator",
        "goal": "Assign available teams, vehicles, and supplies from nearest reachable bases to highest-priority zones.",
        "input_schema": "ranked_zones, resources.json, road_graph",
        "output_schema": "{ assignments: list, unmet_needs: list, remaining_units: dict }",
        "constraints": [
            "Process zones in strict priority order.",
            "Never exceed available base unit capacity.",
            "Report all unmet needs explicitly.",
        ],
        "refusal_rules": "If no unit is available or no passable route exists, record an unmet need instead of fabricating a route.",
    },
]
