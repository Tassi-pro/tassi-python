"""Tests pour la ressource Shipment"""
import pytest
import responses
from tassi import Tassi, Shipment
from tassi.error import ApiConnectionError


class TestShipment:
    """Tests pour Shipment"""

    def setup_method(self):
        """Configuration avant chaque test"""
        Tassi.set_api_key('test_api_key')
        Tassi.set_environment('sandbox')

    @responses.activate
    def test_create(self):
        """Test de création d'expédition"""
        mock_response = {
            "delivery_options": [
                {
                    "id": 17,
                    "option_type": "economy",
                    "estimated_days": 1,
                    "cost": "14.0",
                    "strategy": "cheapest",
                    "route": {
                        "id": 17,
                        "origin": "Cotonou",
                        "destination": "Porto-Novo",
                        "total_cost": "14.0",
                        "status": "planned"
                    }
                },
                {
                    "id": 16,
                    "option_type": "express",
                    "estimated_days": 1,
                    "cost": "14.0",
                    "strategy": "fastest",
                    "route": {"id": 16}
                }
            ]
        }

        responses.add(
            responses.POST,
            'https://tassi-api.exanora.com/shipments',
            json=mock_response,
            status=200
        )

        payload = {
            "marketplace_id": "7",
            "customer": {
                "firstname": "Test",
                "lastname": "User",
                "email": "test@example.com",
                "address": "Cotonou",
                "city": "Cotonou",
                "country_code": "BJ"
            },
            "pickup_point_id": 4,
            "package": {
                "description": "Test package",
                "weight": 5,
                "dimensions": "10x10x10",
                "declared_value": "100",
                "insurance": False
            }
        }

        result = Shipment.create(payload)

        assert hasattr(result, 'delivery_options')
        assert len(result.delivery_options) == 2
        assert result.delivery_options[0].option_type == "economy"
        assert result.delivery_options[0].cost == "14.0"
        assert result.delivery_options[0].route.id == 17

    @responses.activate
    def test_create_validation_error(self):
        """Test d'erreur de validation"""
        responses.add(
            responses.POST,
            'https://tassi-api.exanora.com/shipments',
            json={"error": "Missing required fields"},
            status=400
        )

        with pytest.raises(ApiConnectionError):
            Shipment.create({"marketplace_id": "1"})

    @responses.activate
    def test_confirm(self):
        """Test de confirmation d'expédition"""
        mock_response = {
            "movement": {
                "id": 26,
                "action": "debit",
                "description": "Shipment cost for route ID 17",
                "amount": "14.0",
                "wallet_id": 7,
                "created_at": "2025-12-19T15:50:50.413Z"
            },
            "message": "shipment confirmed successfully"
        }

        responses.add(
            responses.POST,
            'https://tassi-api.exanora.com/shipments/confirm',
            json=mock_response,
            status=200
        )

        result = Shipment.confirm(route_id=17)

        assert result.message == "shipment confirmed successfully"
        assert result.movement.id == 26
        assert result.movement.action == "debit"
        assert result.movement.amount == "14.0"

    @responses.activate
    def test_confirm_invalid_route(self):
        """Test de confirmation avec route invalide"""
        responses.add(
            responses.POST,
            'https://tassi-api.exanora.com/shipments/confirm',
            json={"error": "Route not found"},
            status=404
        )

        with pytest.raises(ApiConnectionError) as exc_info:
            Shipment.confirm(route_id=99999)

        assert exc_info.value.http_status == 404

    @responses.activate
    def test_full_workflow(self):
        """Test du workflow complet create -> confirm"""
        responses.add(
            responses.POST,
            'https://tassi-api.exanora.com/shipments',
            json={"delivery_options": [{"id": 17, "option_type": "economy", "route": {"id": 17}}]},
            status=200
        )

        responses.add(
            responses.POST,
            'https://tassi-api.exanora.com/shipments/confirm',
            json={"movement": {"id": 1, "action": "debit", "amount": "14.0"}, "message": "shipment confirmed successfully"},
            status=200
        )

        # Create
        options = Shipment.create({"marketplace_id": "7"})
        route_id = options.delivery_options[0].route.id

        # Confirm
        result = Shipment.confirm(route_id=route_id)
        assert result.message == "shipment confirmed successfully"