"""Ressource Shipment"""
from .resource import Resource
from .util import array_to_tassi_object


class Shipment(Resource):
    """Gestion des expéditions"""

    @classmethod
    def create(cls, params=None, headers=None):
        """Crée une expédition et retourne les options de livraison"""
        if params is None:
            params = {}
        if headers is None:
            headers = {}

        url = cls.class_path()
        response = cls._static_request('post', url, params, headers)
        return array_to_tassi_object(response['data'], response['options'])

    @classmethod
    def confirm(cls, route_id, headers=None):
        """Confirme une expédition avec la route choisie"""
        if headers is None:
            headers = {}

        url = f"{cls.class_path()}/confirm"
        params = {"route_id": route_id}

        response = cls._static_request('post', url, params, headers)
        return array_to_tassi_object(response['data'], response['options'])