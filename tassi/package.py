"""Ressource Package"""
from .resource import Resource
from .util import array_to_tassi_object


class Package(Resource):
    """Gestion des packages"""

    @classmethod
    def retrieve(cls, id, headers=None):
        """Récupère un package"""
        if headers is None:
            headers = {}
        return cls._retrieve(id, headers)

    @classmethod
    def all(cls, params=None, headers=None):
        """Liste tous les packages"""
        if params is None:
            params = {}
        if headers is None:
            headers = {}
        return cls._all(params, headers)

    @classmethod
    def update(cls, id, params=None, headers=None):
        """Met à jour un package"""
        if params is None:
            params = {}
        if headers is None:
            headers = {}
        return cls._update(id, params, headers)