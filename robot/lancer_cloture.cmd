@echo off
rem Lanceur appelé par le flux Power Automate Desktop : lancer_cloture.cmd DOSSIER_DE_DEPOT AAAA-MM
rem Rend le code de sortie de la chaîne (0 pack prêt, 1 dépôt incomplet, 2 contrôle bloquant, 3 écart de calcul).
chcp 65001 >nul
cd /d "%~dp0.."
set PYTHONIOENCODING=utf-8
python -W ignore cloture\cloturer.py %1 %2
exit /b %ERRORLEVEL%
