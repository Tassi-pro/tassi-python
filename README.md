# Tassi Python SDK

SDK Python officiel pour l'API Tassi - Solution complète de logistique et d'expédition.

> **Nouveau ?** Consultez le [Guide de démarrage rapide](QUICKSTART.md) pour une installation pas à pas.

## Table des matières

- [Installation](#installation)
- [Configuration](#configuration)
- [Ressources disponibles](#ressources-disponibles)
  - [Package](#package)
  - [Shipment](#shipment)
  - [Marketplace](#marketplace)
- [Gestion des erreurs](#gestion-des-erreurs)
- [Tests](#tests)
- [Support](#support-et-contribution)

## Installation

### Prérequis
- Python 3.8 ou supérieur
- pip installé

### Installation depuis GitHub

```bash
# Créer un environnement virtuel (recommandé)
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# OU
venv\Scripts\activate     # Windows

# Installer le SDK
pip install git+https://github.com/Tassi-pro/tassi-python.git
```

### Vérification

```bash
python -c "from tassi import Tassi; print('Version:', Tassi.VERSION)"
```

## Configuration

```python
from tassi import Tassi

Tassi.set_api_key("votre_cle_api")
Tassi.set_environment("sandbox")  # ou "live"
```

### Configuration avec variables d'environnement

```python
import os
from dotenv import load_dotenv
from tassi import Tassi

load_dotenv()

Tassi.set_api_key(os.getenv('TASSI_API_KEY'))
Tassi.set_environment(os.getenv('TASSI_ENVIRONMENT', 'sandbox'))
```

---

## Ressources disponibles

### Package

Gestion des colis : consultation, mise à jour et suivi.

#### Lister tous les packages

```python
from tassi import Package

result = Package.all()

for pkg in result.packages:
    print(f"{pkg.tracking_number} - {pkg.status}")
```

#### Récupérer un package

```python
package = Package.retrieve(4)

print(f"ID: {package.id}")
print(f"Tracking: {package.tracking_number}")
print(f"Status: {package.status}")
print(f"Description: {package.description}")
print(f"Poids: {package.weight}")
print(f"Dimensions: {package.dimensions}")
print(f"Valeur déclarée: {package.declared_value} {package.currency}")
```

#### Mettre à jour un package

```python
updated = Package.update(4, {
    "description": "Nouvelle description",
    "weight": "15.0"
})

print(f"Description: {updated.description}")
print(f"Poids: {updated.weight}")
```

#### Méthodes disponibles

| Méthode | Description |
|---------|-------------|
| `Package.all(params=None)` | Liste tous les packages |
| `Package.retrieve(id)` | Récupère un package par ID |
| `Package.update(id, params)` | Met à jour un package |

---

### Shipment

Création et confirmation des expéditions.

#### Créer une expédition

La création retourne les options de livraison disponibles.

```python
from tassi import Shipment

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

result = Shipment.create(shipment_data)

for option in result.delivery_options:
    print(f"Type: {option.option_type}")
    print(f"Coût: {option.cost}")
    print(f"Délai: {option.estimated_days} jour(s)")
    print(f"Route ID: {option.route.id}")
    print("---")
```

#### Confirmer une expédition

Après avoir choisi une option, confirmer avec le `route_id`.

```python
route_id = result.delivery_options[0].route.id

confirmation = Shipment.confirm(route_id=route_id)

print(f"Message: {confirmation.message}")
print(f"Action: {confirmation.movement.action}")
print(f"Montant: {confirmation.movement.amount}")
```

#### Méthodes disponibles

| Méthode | Description |
|---------|-------------|
| `Shipment.create(params)` | Crée une expédition, retourne les options |
| `Shipment.confirm(route_id)` | Confirme l'expédition avec la route choisie |

---

### Marketplace

Gestion des marketplaces et de leurs portefeuilles.

#### Récupérer une marketplace

```python
from tassi import Marketplace

marketplace = Marketplace.retrieve(1)

print(f"Nom: {marketplace.name}")
print(f"API Name: {marketplace.api_name}")
print(f"Website: {marketplace.website}")
print(f"Active: {marketplace.is_active}")
print(f"Pays: {marketplace.country_code}")
print(f"Packages: {marketplace.packages_count}")
print(f"Clients: {marketplace.customers_count}")
```

#### Mettre à jour une marketplace

```python
updated = Marketplace.update(1, {
    "website": "nouveau-site.com",
    "is_active": True
})

print(f"Website: {updated.website}")
```

#### Consulter l'historique du portefeuille

```python
marketplace = Marketplace.retrieve(1)
history = marketplace.get_wallet_history()

print(f"Nombre de mouvements: {len(history.wallet_movements)}")

for movement in history.wallet_movements:
    print(f"{movement.action}: {movement.amount} - {movement.description}")
    print(f"Date: {movement.created_at}")
    print("---")
```

#### Méthodes disponibles

| Méthode | Description |
|---------|-------------|
| `Marketplace.retrieve(id)` | Récupère une marketplace |
| `Marketplace.update(id, params)` | Met à jour une marketplace |
| `marketplace.get_wallet_history()` | Historique du portefeuille |

---

## Gestion des erreurs

```python
from tassi import Package, Shipment
from tassi.error import (
    TassiError,
    InvalidRequestError,
    ApiConnectionError,
    AuthenticationError,
    NotFoundError,
    ValidationError
)

try:
    package = Package.retrieve(99999)
except NotFoundError:
    print("Ressource non trouvée")
except ApiConnectionError as e:
    print(f"Erreur API (HTTP {e.http_status}): {e}")
except InvalidRequestError as e:
    print(f"Paramètres invalides: {e}")
except AuthenticationError:
    print("Erreur d'authentification - vérifiez votre clé API")
except TassiError as e:
    print(f"Erreur: {e}")
```

### Types d'erreurs

| Exception | Description |
|-----------|-------------|
| `TassiError` | Erreur de base |
| `InvalidRequestError` | Paramètres invalides |
| `ApiConnectionError` | Erreur HTTP |
| `AuthenticationError` | Authentification échouée |
| `NotFoundError` | Ressource non trouvée (404) |
| `ValidationError` | Validation échouée |

---

## Tests

```bash
# Installer les dépendances de dev
pip install -e .[dev]

# Lancer les tests
pytest

# Avec couverture
pytest --cov=tassi
```

---

## Structure du projet

```
tassi-python/
├── tassi/
│   ├── __init__.py
│   ├── tassi.py           # Configuration
│   ├── package.py         # Ressource Package
│   ├── shipment.py        # Ressource Shipment
│   ├── marketplace.py     # Ressource Marketplace
│   ├── resource.py        # Classe de base
│   ├── requestor.py       # Client HTTP
│   ├── error.py           # Exceptions
│   └── util.py            # Utilitaires
├── tests/
├── setup.py
└── README.md
```

---

## Support et contribution

- **Issues** : [GitHub Issues](https://github.com/Tassi-pro/tassi-python/issues)
- **Documentation API** : https://tassi-api.exanora.com

### Contribution

1. Fork le projet
2. Créer une branche (`git checkout -b feature/ma-feature`)
3. Commit (`git commit -am 'Ajout feature'`)
4. Push (`git push origin feature/ma-feature`)
5. Créer une Pull Request

---

## Informations

- **Version** : 1.0.0
- **Python** : >= 3.8
- **Licence** : MIT

---

**Tassi Python SDK** - Simplifiez vos intégrations logistiques