#!/bin/zsh
# Ouvre l'application NetAnim (compilée avec Qt 5). Ensuite : bouton « dossier » en haut à
# gauche -> choisir netanim/port_tanger_med.xml -> bouton Play.
cd "$(dirname "$0")/netanim-src" && ./NetAnim &
