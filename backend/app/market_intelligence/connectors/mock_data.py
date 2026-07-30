"""Mock intelligence data for testing."""


def get_mock_economic_events(source_id: str) -> list[dict]:
    return [
        {"type": "economic_event", "id": "mock_01", "source_id": source_id,
         "currency": "USD", "event_name": "Non-Farm Employment Change",
         "event_time": "2024-01-15T13:30:00+00:00", "impact_level": "high",
         "previous_value": "228K", "forecast_value": "200K",
         "category": "employment", "description": "Monthly NFP change"},
        {"type": "economic_event", "id": "mock_02", "source_id": source_id,
         "currency": "EUR", "event_name": "ECB Interest Rate Decision",
         "event_time": "2024-01-18T12:15:00+00:00", "impact_level": "high",
         "previous_value": "4.50%", "forecast_value": "4.25%",
         "category": "central_bank", "description": "ECB rate decision"},
        {"type": "economic_event", "id": "mock_03", "source_id": source_id,
         "currency": "USD", "event_name": "CPI m/m",
         "event_time": "2024-01-16T13:30:00+00:00", "impact_level": "high",
         "previous_value": "0.3%", "forecast_value": "0.2%",
         "category": "inflation", "description": "CPI month over month"},
        {"type": "economic_event", "id": "mock_04", "source_id": source_id,
         "currency": "GBP", "event_name": "BOE Interest Rate Decision",
         "event_time": "2024-02-01T12:00:00+00:00", "impact_level": "high",
         "previous_value": "5.25%", "forecast_value": "5.00%",
         "category": "central_bank", "description": "BOE rate decision"},
        {"type": "economic_event", "id": "mock_05", "source_id": source_id,
         "currency": "JPY", "event_name": "Tankan Survey",
         "event_time": "2024-01-22T23:50:00+00:00", "impact_level": "medium",
         "previous_value": "13", "forecast_value": "12",
         "category": "business_survey", "description": "BOJ Tankan survey"},
    ]
