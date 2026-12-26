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

## 4. Publication sur GitHub

Créer d'abord un dépôt **public** vide nommé `RSD_A3` sur github.com (sans README). Remplacer les valeurs en majuscules.

```bash
sudo apt install git
printf ".venv/\n__pycache__/\n" >> .gitignore
git init
git config user.name "YOUR NAME"
git config user.email "YOUR_EMAIL"
git add .
git commit -m "First version of the RSD_A3 web app"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/RSD_A3.git
git push -u origin main
```

Si un mot de passe est demandé, utiliser un « personal access token » GitHub.

## 5. Mise en ligne avec Render

1. Se connecter sur render.com avec GitHub.
2. **New → Web Service**, puis choisir `RSD_A3`.
3. Build Command : `pip install -r requirements.txt`
4. Start Command : `gunicorn app:app`
5. Choisir le plan gratuit, puis **Create Web Service**.

Un site gratuit se met en veille : l'ouvrir quelques minutes avant la démonstration.

## 6. Après chaque modification

```bash
git add .
git commit -m "Describe your change"
git push
```
