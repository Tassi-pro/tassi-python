# Guide de démarrage rapide - Tassi Python SDK

Ce guide vous accompagne pour installer et tester le SDK Tassi.

## Installation

### 1. Créer le projet

```bash
mkdir mon-projet-tassi
cd mon-projet-tassi
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
```

### 2. Installer le SDK

```bash
pip install git+https://github.com/Tassi-pro/tassi-python.git
```

### 3. Vérifier l'installation

```bash
python -c "from tassi import Tassi; print('Version:', Tassi.VERSION)"
```

---

## Configuration

Créez un fichier `config.py` :

```python
from tassi import Tassi

Tassi.set_api_key("votre_cle_api")
Tassi.set_environment("sandbox")
```

---

## Tester les fonctionnalités

### Tester Package

Créez `test_package.py` :

```python
from tassi import Tassi, Package

Tassi.set_api_key("votre_cle_api")
Tassi.set_environment("sandbox")

# 1. Lister les packages
print("=== Liste des packages ===")
result = Package.all()
for pkg in result.packages:
    print(f"  {pkg.id}: {pkg.tracking_number} - {pkg.status}")

# 2. Récupérer un package
print("\n=== Détail package ===")
package = Package.retrieve(4)
print(f"  Tracking: {package.tracking_number}")
print(f"  Status: {package.status}")
print(f"  Description: {package.description}")
print(f"  Poids: {package.weight}")

# 3. Mettre à jour un package
print("\n=== Mise à jour package ===")
updated = Package.update(4, {"description": "Description mise à jour"})
print(f"  Nouvelle description: {updated.description}")
```

Exécuter :

```bash
python test_package.py
```

---

### Tester Shipment

Créez `test_shipment.py` :

```python
from tassi import Tassi, Shipment

Tassi.set_api_key("votre_cle_api")
Tassi.set_environment("sandbox")

# Données de l'expédition
shipment_data = {
    "marketplace_id": "1",
    "customer": {
        "first_name": "John",
        "last_name": "Doe",
        "email": "john@example.com",
        "address": "123 Main St",
        "city": "Cotonou",
        "country_code": "BJ"
    },
    "pickup_point_id": 4,
    "package": {
        "description": "Colis test",
        "weight": 5,
        "dimensions": "10x10x10",
        "declared_value": "100",
        "currency": "XOF",
        "insurance": False
    }
}

# 1. Créer l'expédition (obtenir les options)
print("=== Création expédition ===")
result = Shipment.create(shipment_data)

print("Options disponibles :")
for option in result.delivery_options:
    print(f"  - {option.option_type}: {option.cost} ({option.estimated_days}j)")
    print(f"    Route ID: {option.route.id}")

# 2. Confirmer avec la première option
print("\n=== Confirmation ===")
route_id = result.delivery_options[0].route.id
confirmation = Shipment.confirm(route_id=route_id)

print(f"  Message: {confirmation.message}")
print(f"  Montant débité: {confirmation.movement.amount}")
```

Exécuter :

```bash
python test_shipment.py
```

---

### Tester Marketplace

Créez `test_marketplace.py` :

```python
from tassi import Tassi, Marketplace

Tassi.set_api_key("votre_cle_api")
Tassi.set_environment("sandbox")

# 1. Récupérer une marketplace
print("=== Détail marketplace ===")
marketplace = Marketplace.retrieve(1)
print(f"  Nom: {marketplace.name}")
print(f"  API Name: {marketplace.api_name}")
print(f"  Active: {marketplace.is_active}")
print(f"  Packages: {marketplace.packages_count}")

# 2. Mettre à jour
print("\n=== Mise à jour ===")
updated = Marketplace.update(1, {"website": "nouveau-site.com"})
print(f"  Website: {updated.website}")

# 3. Historique wallet
print("\n=== Historique wallet ===")
history = marketplace.get_wallet_history()
print(f"  Mouvements: {len(history.wallet_movements)}")

for m in history.wallet_movements[:3]:
    print(f"  - {m.action}: {m.amount}")
```

Exécuter :

```bash
python test_marketplace.py
```

---

## Tester la gestion des erreurs

Créez `test_errors.py` :

```python
from tassi import Tassi, Package, Shipment
from tassi.error import (
    TassiError,
    NotFoundError,
    ApiConnectionError,
    InvalidRequestError
)

Tassi.set_api_key("votre_cle_api")
Tassi.set_environment("sandbox")

# Test NotFoundError
print("=== Test NotFoundError ===")
try:
    Package.retrieve(99999)
except NotFoundError:
    print("  ✓ NotFoundError capturée")

# Test InvalidRequestError
print("\n=== Test InvalidRequestError ===")
try:
    Package.retrieve(None)
except InvalidRequestError:
    print("  ✓ InvalidRequestError capturée")

# Test ApiConnectionError
print("\n=== Test ApiConnectionError ===")
try:
    Shipment.confirm(route_id=99999)
except ApiConnectionError as e:
    print(f"  ✓ ApiConnectionError capturée (HTTP {e.http_status})")
```

Exécuter :

```bash
python test_errors.py
```

---

## Script de test complet

Créez `test_all.py` pour tester toutes les fonctionnalités :

```python
from tassi import Tassi, Package, Shipment, Marketplace
from tassi.error import TassiError

Tassi.set_api_key("votre_cle_api")
Tassi.set_environment("sandbox")

def test_packages():
    print("\n" + "="*50)
    print("PACKAGES")
    print("="*50)

    # List
    result = Package.all()
    print(f"✓ Package.all() - {len(result.packages)} packages")

    # Retrieve
    if result.packages:
        pkg = Package.retrieve(result.packages[0].id)
        print(f"✓ Package.retrieve() - {pkg.tracking_number}")

def test_shipments():
    print("\n" + "="*50)
    print("SHIPMENTS")
    print("="*50)

    data = {
        "marketplace_id": "1",
        "customer": {
            "first_name": "Test",
            "last_name": "User",
            "email": "test@example.com",
            "address": "Test Address",
            "city": "Cotonou",
            "country_code": "BJ"
        },
        "pickup_point_id": 4,
        "package": {
            "description": "Test",
            "weight": 1,
            "dimensions": "10x10x10",
            "declared_value": "50",
            "currency": "XOF"
        }
    }

    # Create
    result = Shipment.create(data)
    print(f"✓ Shipment.create() - {len(result.delivery_options)} options")

    # Confirm
    route_id = result.delivery_options[0].route.id
    conf = Shipment.confirm(route_id=route_id)
    print(f"✓ Shipment.confirm() - {conf.message}")

def test_marketplaces():
    print("\n" + "="*50)
    print("MARKETPLACES")
    print("="*50)

    # Retrieve
    mp = Marketplace.retrieve(1)
    print(f"✓ Marketplace.retrieve() - {mp.name}")

    # Wallet history
    history = mp.get_wallet_history()
    print(f"✓ get_wallet_history() - {len(history.wallet_movements)} mouvements")

if __name__ == "__main__":
    print("TASSI SDK - Tests")
    print(f"Version: {Tassi.VERSION}")

    try:
        test_packages()
        test_shipments()
        test_marketplaces()
        print("\n" + "="*50)
        print("✓ Tous les tests passés")
    except TassiError as e:
        print(f"\n✗ Erreur: {e}")
```

Exécuter :

```bash
python test_all.py
```

---

## Structure recommandée

```
mon-projet-tassi/
├── venv/
├── .env
├── .gitignore
├── config.py
├── test_package.py
├── test_shipment.py
├── test_marketplace.py
└── test_all.py
```

### .gitignore

```
venv/
.env
__pycache__/
*.pyc
```

### .env

```
TASSI_API_KEY=votre_cle_api
TASSI_ENVIRONMENT=sandbox
```

---

## Récapitulatif des méthodes

| Ressource | Méthode | Description |
|-----------|---------|-------------|
| **Package** | `all()` | Lister les packages |
| | `retrieve(id)` | Récupérer un package |
| | `update(id, params)` | Mettre à jour |
| **Shipment** | `create(params)` | Créer, obtenir options |
| | `confirm(route_id)` | Confirmer l'expédition |
| **Marketplace** | `retrieve(id)` | Récupérer une marketplace |
| | `update(id, params)` | Mettre à jour |
| | `get_wallet_history()` | Historique wallet |

---

## Besoin d'aide ?

- **Documentation** : [README.md](README.md)
- **Issues** : [GitHub Issues](https://github.com/Tassi-pro/tassi-python/issues)

---

Vous êtes prêt à intégrer le SDK Tassi ! 🚀