from math import atan2, cos, radians, sin, sqrt


class TrackingService:
    average_speed_kmh = 40

    @staticmethod
    def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        radius_km = 6371
        dlat = radians(lat2 - lat1)
        dlon = radians(lon2 - lon1)
        a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
        c = 2 * atan2(sqrt(a), sqrt(1 - a))
        return radius_km * c

    def estimate_eta_minutes(self, start_lat: float, start_lon: float, end_lat: float, end_lon: float) -> int:
        distance_km = self.haversine_km(start_lat, start_lon, end_lat, end_lon)
        return max(1, int((distance_km / self.average_speed_kmh) * 60))

    def make_simple_route(self, start_lat: float, start_lon: float, end_lat: float, end_lon: float) -> list[dict]:
        return [
            {"lat": start_lat, "lng": start_lon},
            {"lat": (start_lat + end_lat) / 2, "lng": (start_lon + end_lon) / 2},
            {"lat": end_lat, "lng": end_lon},
        ]
