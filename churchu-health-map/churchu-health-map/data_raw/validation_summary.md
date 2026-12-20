# Validation summary (Phase 2)

```json
{
  "villages": {
    "count": 41,
    "invalid_before": 0
  },
  "points": {
    "count": 41,
    "all_inside_own_polygon": true,
    "codes_match_polygons": true
  },
  "boundary": {
    "derived_area_km2": 226.56,
    "bbbike_ref_area_km2": 201.31,
    "villages_over_5pct_outside_ref": [
      "Khurandih",
      "Dhamansaria",
      "Lara",
      "Chichikhurd",
      "Chichi Kalan",
      "Sarbaha",
      "Bansadih",
      "Hendegara",
      "Daso Khap",
      "Gondwar",
      "Lothe",
      "Potmo",
      "Rahamdaga",
      "Sanri",
      "Ango"
    ]
  },
  "facilities": {
    "count": 10,
    "by_type": {
      "HWC": 6,
      "PHC": 3,
      "CHC": 1
    },
    "inside_derived_outline": 10,
    "not_inside_any_village_polygon": []
  },
  "roads": {
    "segments": 848,
    "highway_counts": {
      "residential": 592,
      "track": 79,
      "unclassified": 78,
      "service": 72,
      "trunk": 12,
      "tertiary": 12,
      "trunk_link": 2,
      "busway": 1
    },
    "bridge_segments": 49,
    "tunnel_segments": 0,
    "named_segments": 0,
    "surface_tagged": 82,
    "linestrings_after_explode": 851,
    "total_length_km": 402.3,
    "components": 12,
    "component_lengths_km": [
      388.52,
      4.2,
      3.7,
      1.67,
      1.21,
      1.2,
      1.11,
      0.29,
      0.21,
      0.17,
      0.04,
      0.03
    ],
    "main_component_share_pct": 96.6
  },
  "village_to_road": {
    "max_m": 3302.8,
    "median_m": 115.4,
    "over_100m": [
      [
        "Khurandih",
        206.9
      ],
      [
        "Nagri",
        168.3
      ],
      [
        "Jordag",
        176.7
      ],
      [
        "Chanaro",
        106.8
      ],
      [
        "Bansadih",
        311.7
      ],
      [
        "Karukhap",
        139.5
      ],
      [
        "Hendegara",
        902.9
      ],
      [
        "Banda",
        592.3
      ],
      [
        "Harhad",
        319.1
      ],
      [
        "Daso Khap",
        324.8
      ],
      [
        "Indra",
        152.0
      ],
      [
        "Bahera",
        223.1
      ],
      [
        "Kajri",
        265.6
      ],
      [
        "Bodra",
        115.4
      ],
      [
        "Pipra",
        925.0
      ],
      [
        "Gondwar",
        3302.8
      ],
      [
        "Lothe",
        1450.8
      ],
      [
        "Potmo",
        987.1
      ],
      [
        "Rahamdaga",
        688.5
      ],
      [
        "Sanri",
        313.6
      ],
      [
        "Ango",
        845.6
      ],
      [
        "Buzurg Nano",
        232.0
      ]
    ],
    "over_500m": [
      [
        "Hendegara",
        902.9
      ],
      [
        "Banda",
        592.3
      ],
      [
        "Pipra",
        925.0
      ],
      [
        "Gondwar",
        3302.8
      ],
      [
        "Lothe",
        1450.8
      ],
      [
        "Potmo",
        987.1
      ],
      [
        "Rahamdaga",
        688.5
      ],
      [
        "Ango",
        845.6
      ]
    ],
    "not_in_main_component": [
      "Pipra"
    ]
  },
  "facility_to_road": {
    "max_m": 311.0,
    "median_m": 59.0,
    "over_100m": [
      [
        "PHC Ango",
        120.1
      ],
      [
        "HWC Oriya",
        135.4
      ],
      [
        "HWC Hendegarha",
        311.0
      ]
    ],
    "over_500m": [],
    "not_in_main_component": []
  },
  "route_ready_note": "Routing is NOT yet approved. Village points with large snap gaps or outside the main component must show 'Road route unavailable' unless checked on the ground or imagery."
}
```