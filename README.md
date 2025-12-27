# Audio Repair

Un outil automatisé pour détecter et réparer les fichiers audio corrompus en les téléchargeant à nouveau depuis YouTube.

## 🎵 Fonctionnalités

- **Analyse des fichiers audio** : Détecte les fichiers corrompus avec ffprobe/ffmpeg
- **Téléchargement automatique** : Récupère une nouvelle version depuis YouTube via yt-dlp
- **Extraction des métadonnées** : Utilise artiste/titre ou le nom du fichier pour la recherche
- **Sauvegarde automatique** : Les fichiers originaux sont conservés avant remplacement
- **Formats supportés** : MP3, FLAC, WAV, M4A, OGG, OPUS, AAC, WMA

## 📋 Prérequis

- Python 3.x
- ffmpeg/ffprobe
- yt-dlp

## 🚀 Utilisation

### Analyser un dossier (sans réparer)
```bash
./audio_repair.py ~/Musique
```

### Analyser et réparer automatiquement
```bash
./audio_repair.py ~/Musique --repair
```

### Simuler la réparation (dry-run)
```bash
./audio_repair.py ~/Musique --dry-run
```

### Analyser un fichier spécifique
```bash
./audio_repair.py fichier.mp3 --repair
```

### Spécifier le dossier de sauvegarde
```bash
./audio_repair.py ~/Musique --repair --backup-dir ~/backups
```

## 📝 Licence

[Ajoutez votre licence ici]

## 🤝 Contribution

Les contributions sont les bienvenues ! N'hésitez pas à ouvrir une issue ou une pull request.
