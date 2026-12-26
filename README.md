# RSD_A3 : Allocation de canaux Wi-Fi

Application web (Flask) qui attribue k canaux Wi-Fi aux points d'accès en minimisant les conflits.

## 1. Installation (une seule fois)

```bash
cd ~/Desktop/project/RSD_A3
sudo apt install python3-venv
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Le fichier `requirements.txt` doit contenir `flask` et `gunicorn`.

## 2. Lancement en local

```bash
cd ~/Desktop/project/RSD_A3
source .venv/bin/activate
python3 app.py
```

Ouvrir http://127.0.0.1:5000. Arrêter avec `Ctrl+C`.

## 3. Tests (facultatif)

```bash
pip install pytest
pytest -v
```


