#!/usr/bin/env python3
"""
Script de réparation automatique de fichiers audio
- Teste l'intégrité des fichiers audio
- Télécharge automatiquement une nouvelle version depuis YouTube si endommagé
"""

import os
import sys
import subprocess
import json
import argparse
import shutil
from pathlib import Path
from typing import Optional, Tuple
import re


# Extensions audio supportées
AUDIO_EXTENSIONS = {'.mp3', '.flac', '.wav', '.m4a', '.ogg', '.opus', '.aac', '.wma'}


def check_dependencies() -> bool:
    """Vérifie que les dépendances sont installées."""
    dependencies = ['ffprobe', 'ffmpeg', 'yt-dlp']
    missing = []

    for dep in dependencies:
        if shutil.which(dep) is None:
            missing.append(dep)

    if missing:
        print(f"❌ Dépendances manquantes: {', '.join(missing)}")
        print("\nInstallation:")
        print("  sudo apt install ffmpeg")
        print("  pip install yt-dlp")
        return False
    return True


def get_audio_metadata(file_path: str) -> Optional[dict]:
    """Extrait les métadonnées d'un fichier audio."""
    try:
        result = subprocess.run(
            ['ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_format', file_path],
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0:
            data = json.loads(result.stdout)
            return data.get('format', {}).get('tags', {})
    except Exception:
        pass
    return None


def test_audio_file(file_path: str) -> Tuple[bool, str]:
    """
    Teste l'intégrité d'un fichier audio.
    Retourne (is_valid, error_message)
    """
    try:
        # Test 1: Vérifier que le fichier peut être lu
        result = subprocess.run(
            ['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
             '-of', 'default=noprint_wrappers=1:nokey=1', file_path],
            capture_output=True,
            text=True,
            timeout=60
        )

        if result.returncode != 0:
            return False, f"Impossible de lire le fichier: {result.stderr.strip()}"

        duration = result.stdout.strip()
        if not duration or duration == 'N/A':
            return False, "Durée invalide ou fichier vide"

        # Test 2: Décoder complètement le fichier pour vérifier l'intégrité
        result = subprocess.run(
            ['ffmpeg', '-v', 'error', '-i', file_path, '-f', 'null', '-'],
            capture_output=True,
            text=True,
            timeout=300
        )

        if result.stderr.strip():
            # Filtrer les erreurs mineures
            errors = result.stderr.strip()
            critical_errors = [
                'Invalid data', 'corrupt', 'error', 'failed',
                'missing', 'invalid', 'damaged', 'broken'
            ]
            for err in critical_errors:
                if err.lower() in errors.lower():
                    return False, f"Erreur de décodage: {errors[:200]}"

        return True, "OK"

    except subprocess.TimeoutExpired:
        return False, "Timeout lors de l'analyse"
    except Exception as e:
        return False, f"Erreur: {str(e)}"


def extract_search_query(file_path: str, metadata: Optional[dict]) -> str:
    """Construit une requête de recherche à partir du fichier."""
    # Essayer d'utiliser les métadonnées
    if metadata:
        artist = metadata.get('artist', metadata.get('ARTIST', ''))
        title = metadata.get('title', metadata.get('TITLE', ''))

        if artist and title:
            return f"{artist} {title}"
        elif title:
            return title

    # Sinon utiliser le nom du fichier
    filename = Path(file_path).stem
    # Nettoyer le nom du fichier
    filename = re.sub(r'[\[\(].*?[\]\)]', '', filename)  # Enlever [xxx] et (xxx)
    filename = re.sub(r'[-_]', ' ', filename)  # Remplacer - et _ par des espaces
    filename = re.sub(r'\s+', ' ', filename).strip()  # Normaliser les espaces

    return filename


def search_and_download(query: str, output_path: str, audio_format: str = 'mp3') -> bool:
    """
    Recherche et télécharge un fichier audio depuis YouTube.
    """
    try:
        print(f"    🔍 Recherche: '{query}'")

        # Construire la commande yt-dlp
        cmd = [
            'yt-dlp',
            '--extract-audio',
            '--audio-format', audio_format,
            '--audio-quality', '0',  # Meilleure qualité
            '--output', output_path,
            '--no-playlist',
            '--max-downloads', '1',
            f'ytsearch1:{query}'  # Recherche YouTube, premier résultat
        ]

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300
        )

        if result.returncode == 0:
            return True
        else:
            print(f"    ⚠️ Erreur yt-dlp: {result.stderr[:200]}")
            return False

    except subprocess.TimeoutExpired:
        print("    ⚠️ Timeout lors du téléchargement")
        return False
    except Exception as e:
        print(f"    ⚠️ Erreur: {e}")
        return False


def repair_audio_file(file_path: str, backup_dir: str, dry_run: bool = False) -> bool:
    """
    Répare un fichier audio corrompu.
    """
    file_path = Path(file_path)
    extension = file_path.suffix.lower()
    audio_format = extension[1:] if extension else 'mp3'

    # Mapper les extensions aux formats yt-dlp
    format_map = {
        'mp3': 'mp3',
        'flac': 'flac',
        'm4a': 'm4a',
        'wav': 'wav',
        'ogg': 'vorbis',
        'opus': 'opus',
        'aac': 'aac'
    }
    audio_format = format_map.get(audio_format, 'mp3')

    # Extraire les métadonnées avant de corrompre
    metadata = get_audio_metadata(str(file_path))
    query = extract_search_query(str(file_path), metadata)

    if dry_run:
        print(f"    [DRY RUN] Téléchargerait: '{query}'")
        return True

    # Créer une sauvegarde
    backup_path = Path(backup_dir) / file_path.name
    backup_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        shutil.move(str(file_path), str(backup_path))
        print(f"    📁 Sauvegarde: {backup_path}")
    except Exception as e:
        print(f"    ⚠️ Impossible de créer la sauvegarde: {e}")
        return False

    # Télécharger le nouveau fichier
    output_template = str(file_path.parent / file_path.stem)

    if search_and_download(query, output_template, audio_format):
        # Vérifier que le fichier a été téléchargé
        expected_file = Path(f"{output_template}.{audio_format}")
        if expected_file.exists():
            # Renommer si nécessaire
            if expected_file != file_path:
                shutil.move(str(expected_file), str(file_path))
            print(f"    ✅ Réparé avec succès!")
            return True
        else:
            # Chercher le fichier téléchargé
            for f in file_path.parent.glob(f"{file_path.stem}.*"):
                if f.suffix.lower() in AUDIO_EXTENSIONS:
                    shutil.move(str(f), str(file_path))
                    print(f"    ✅ Réparé avec succès!")
                    return True

    # Échec - restaurer la sauvegarde
    print(f"    ❌ Échec du téléchargement, restauration de la sauvegarde")
    shutil.move(str(backup_path), str(file_path))
    return False


def scan_directory(directory: str, recursive: bool = True) -> list:
    """Scan un répertoire pour les fichiers audio."""
    audio_files = []
    path = Path(directory)

    pattern = '**/*' if recursive else '*'

    for file_path in path.glob(pattern):
        if file_path.is_file() and file_path.suffix.lower() in AUDIO_EXTENSIONS:
            audio_files.append(str(file_path))

    return sorted(audio_files)


def main():
    parser = argparse.ArgumentParser(
        description='Réparateur automatique de fichiers audio',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples:
  %(prog)s ~/Musique                    # Analyser le dossier Musique
  %(prog)s ~/Musique --repair           # Analyser et réparer
  %(prog)s ~/Musique --dry-run          # Simuler sans modifier
  %(prog)s fichier.mp3                  # Analyser un seul fichier
        """
    )

    parser.add_argument('path', help='Fichier ou dossier à analyser')
    parser.add_argument('--repair', '-r', action='store_true',
                        help='Réparer automatiquement les fichiers corrompus')
    parser.add_argument('--dry-run', '-n', action='store_true',
                        help='Simuler sans modifier les fichiers')
    parser.add_argument('--backup-dir', '-b', default='./audio_backup',
                        help='Dossier pour les sauvegardes (défaut: ./audio_backup)')
    parser.add_argument('--no-recursive', action='store_true',
                        help='Ne pas scanner les sous-dossiers')
    parser.add_argument('--verbose', '-v', action='store_true',
                        help='Afficher plus de détails')

    args = parser.parse_args()

    # Vérifier les dépendances
    if not check_dependencies():
        sys.exit(1)

    # Déterminer les fichiers à analyser
    target_path = Path(args.path).expanduser().resolve()

    if not target_path.exists():
        print(f"❌ Chemin introuvable: {target_path}")
        sys.exit(1)

    if target_path.is_file():
        audio_files = [str(target_path)]
    else:
        print(f"🔍 Scan du dossier: {target_path}")
        audio_files = scan_directory(str(target_path), not args.no_recursive)

    if not audio_files:
        print("Aucun fichier audio trouvé.")
        sys.exit(0)

    print(f"📂 {len(audio_files)} fichier(s) audio trouvé(s)\n")

    # Analyser les fichiers
    corrupted_files = []
    valid_files = []

    for i, file_path in enumerate(audio_files, 1):
        rel_path = Path(file_path).name
        print(f"[{i}/{len(audio_files)}] {rel_path}", end=' ')

        is_valid, message = test_audio_file(file_path)

        if is_valid:
            print("✅")
            valid_files.append(file_path)
        else:
            print(f"❌ {message}")
            corrupted_files.append((file_path, message))

    # Résumé
    print(f"\n{'='*50}")
    print(f"📊 Résumé:")
    print(f"   ✅ Fichiers valides: {len(valid_files)}")
    print(f"   ❌ Fichiers corrompus: {len(corrupted_files)}")

    if not corrupted_files:
        print("\n🎉 Tous les fichiers sont en bon état!")
        sys.exit(0)

    # Réparer si demandé
    if args.repair or args.dry_run:
        print(f"\n{'='*50}")
        mode = "[DRY RUN] " if args.dry_run else ""
        print(f"{mode}🔧 Réparation des fichiers corrompus:\n")

        repaired = 0
        failed = 0

        for file_path, error in corrupted_files:
            print(f"  📄 {Path(file_path).name}")
            if repair_audio_file(file_path, args.backup_dir, args.dry_run):
                repaired += 1
            else:
                failed += 1
            print()

        print(f"{'='*50}")
        print(f"📊 Résultat de la réparation:")
        print(f"   ✅ Réparés: {repaired}")
        print(f"   ❌ Échecs: {failed}")

        if not args.dry_run and repaired > 0:
            print(f"\n📁 Sauvegardes dans: {Path(args.backup_dir).resolve()}")
    else:
        print("\n💡 Utilisez --repair pour réparer automatiquement les fichiers")


if __name__ == '__main__':
    main()
