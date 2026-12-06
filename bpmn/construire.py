"""Écrit les deux processus de clôture en BPMN 2.0 (XML standard, ouvrable dans bpmn.io ou Camunda Modeler),
avec leur mise en page : couloirs (lanes) par acteur, une colonne par étape.
Usage : python bpmn/construire.py   ->  bpmn/cloture_actuelle.bpmn, bpmn/cloture_cible.bpmn
"""
from pathlib import Path
from xml.sax.saxutils import escape

ICI = Path(__file__).resolve().parent
TAILLE = {"task": (120, 72), "userTask": (120, 72), "serviceTask": (120, 72), "sendTask": (120, 72),
          "exclusiveGateway": (50, 50), "startEvent": (36, 36), "endEvent": (36, 36), "intermediateCatchEvent": (36, 36)}
X0, LABEL, COL, HAUT_COULOIR = 40, 30, 165, 170


def construire(nom, titre, couloirs, noeuds, flux, notes, sortie):
    """noeuds : (id, type, libellé, couloir, colonne) ; flux : (source, cible, libellé ou '') ;
    notes : (id du nœud annoté, texte) ; une note se place au-dessus de son nœud."""
    pos = {}
    for i, t, lib, c, col in noeuds:
        w, h = TAILLE[t]
        cx = X0 + LABEL + 40 + col * COL + 60
        cy = couloirs.index(c) * HAUT_COULOIR + HAUT_COULOIR / 2 + 12
        pos[i] = (cx - w / 2, cy - h / 2, w, h)
    largeur = LABEL + 80 + (max(n[4] for n in noeuds) + 1) * COL
    hauteur = len(couloirs) * HAUT_COULOIR

    def bord(i, cote):
        x, y, w, h = pos[i]
        return {"d": (x + w, y + h / 2), "g": (x, y + h / 2), "b": (x + w / 2, y + h), "h": (x + w / 2, y)}[cote]

    def chemin(s, c):
        (sx, sy, sw, sh), (tx, ty, tw, th) = pos[s], pos[c]
        scx, scy, tcx, tcy = sx + sw / 2, sy + sh / 2, tx + tw / 2, ty + th / 2
        if abs(tcx - scx) < 1:  # même colonne, autre couloir : vertical
            return [bord(s, "b"), bord(c, "h")] if tcy > scy else [bord(s, "h"), bord(c, "b")]
        if tcx > scx:  # vers la droite : coude au milieu
            a, b = bord(s, "d"), bord(c, "g")
            if abs(a[1] - b[1]) < 1:
                return [a, b]
            xm = (a[0] + b[0]) / 2
            return [a, (xm, a[1]), (xm, b[1]), b]
        couloir = int(scy // HAUT_COULOIR)
        if tcy > scy + 1:  # retour vers un couloir plus bas : par le bas du couloir de départ
            yc = (couloir + 1) * HAUT_COULOIR - 12
            return [bord(s, "b"), (scx, yc), (tcx, yc), bord(c, "h")]
        if tcy < scy - 1:  # retour vers un couloir plus haut : par le haut du couloir de départ
            yc = couloir * HAUT_COULOIR + 12
            return [bord(s, "h"), (scx, yc), (tcx, yc), bord(c, "b")]
        yc = (couloir + 1) * HAUT_COULOIR - 12  # même couloir : par le bas
        return [bord(s, "b"), (scx, yc), (tcx, yc), bord(c, "b")]

    sem, di = [], []
    lanes = []
    for k, c in enumerate(couloirs):
        refs = "".join(f"<bpmn:flowNodeRef>{n[0]}</bpmn:flowNodeRef>" for n in noeuds if n[3] == c)
        lanes.append(f'<bpmn:lane id="L{k}" name="{escape(c)}">{refs}</bpmn:lane>')
        di.append(f'<bpmndi:BPMNShape id="L{k}_di" bpmnElement="L{k}" isHorizontal="true">'
                  f'<dc:Bounds x="{X0 + LABEL}" y="{k * HAUT_COULOIR}" width="{largeur - LABEL}" height="{HAUT_COULOIR}"/></bpmndi:BPMNShape>')
    entrants = {}
    for k, (s, c, lib) in enumerate(flux):
        entrants.setdefault(c, []).append(f"F{k}")
    sortants = {}
    for k, (s, c, lib) in enumerate(flux):
        sortants.setdefault(s, []).append(f"F{k}")
    for i, t, lib, c, col in noeuds:
        io = "".join(f"<bpmn:incoming>{f}</bpmn:incoming>" for f in entrants.get(i, [])) + \
             "".join(f"<bpmn:outgoing>{f}</bpmn:outgoing>" for f in sortants.get(i, []))
        extra = "<bpmn:timerEventDefinition/>" if t in ("startEvent", "intermediateCatchEvent") and "⏱" in lib else ""
        sem.append(f'<bpmn:{t} id="{i}" name="{escape(lib.replace("⏱ ", ""))}">{io}{extra}</bpmn:{t}>')
        x, y, w, h = pos[i]
        lab = ""
        if t in ("exclusiveGateway", "startEvent", "endEvent", "intermediateCatchEvent"):
            lab = f'<bpmndi:BPMNLabel><dc:Bounds x="{x - 30}" y="{y + h + 4}" width="{w + 60}" height="28"/></bpmndi:BPMNLabel>'
        di.append(f'<bpmndi:BPMNShape id="{i}_di" bpmnElement="{i}"{" isMarkerVisible=\"true\"" if t == "exclusiveGateway" else ""}>'
                  f'<dc:Bounds x="{x}" y="{y}" width="{w}" height="{h}"/>{lab}</bpmndi:BPMNShape>')
    for k, (s, c, lib) in enumerate(flux):
        sem.append(f'<bpmn:sequenceFlow id="F{k}" name="{escape(lib)}" sourceRef="{s}" targetRef="{c}"/>')
        pts = chemin(s, c)
        wps = "".join(f'<di:waypoint x="{px:.0f}" y="{py:.0f}"/>' for px, py in pts)
        lab = ""
        if lib:
            (ax, ay), (bx, by) = pts[0], pts[1]
            lx, ly = (ax + 10, ay - 22) if by < ay else (ax + 10, ay + 34) if by > ay else (ax + 8, ay - 18)
            lab = f'<bpmndi:BPMNLabel><dc:Bounds x="{lx}" y="{ly}" width="30" height="14"/></bpmndi:BPMNLabel>'
        di.append(f'<bpmndi:BPMNEdge id="F{k}_di" bpmnElement="F{k}">{wps}{lab}</bpmndi:BPMNEdge>')
    for k, (i, texte) in enumerate(notes):
        x, y, w, h = pos[i]
        sem.append(f'<bpmn:textAnnotation id="N{k}"><bpmn:text>{escape(texte)}</bpmn:text></bpmn:textAnnotation>'
                   f'<bpmn:association id="A{k}" sourceRef="{i}" targetRef="N{k}"/>')
        ny = y - 44
        di.append(f'<bpmndi:BPMNShape id="N{k}_di" bpmnElement="N{k}"><dc:Bounds x="{x + 4}" y="{ny}" width="{w + 30}" height="30"/></bpmndi:BPMNShape>'
                  f'<bpmndi:BPMNEdge id="A{k}_di" bpmnElement="A{k}"><di:waypoint x="{x + w / 2}" y="{y}"/><di:waypoint x="{x + w / 2}" y="{ny + 30}"/></bpmndi:BPMNEdge>')
    xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI"
  xmlns:dc="http://www.omg.org/spec/DD/20100524/DC" xmlns:di="http://www.omg.org/spec/DD/20100524/DI"
  id="D_{nom}" targetNamespace="https://github.com/valentinratigniet-byte/projet-32-cloture-mensuelle">
<bpmn:collaboration id="C_{nom}"><bpmn:participant id="P_{nom}" name="{escape(titre)}" processRef="{nom}"/></bpmn:collaboration>
<bpmn:process id="{nom}" isExecutable="false"><bpmn:laneSet id="LS_{nom}">{"".join(lanes)}</bpmn:laneSet>
{chr(10).join(sem)}
</bpmn:process>
<bpmndi:BPMNDiagram id="BD_{nom}"><bpmndi:BPMNPlane id="BP_{nom}" bpmnElement="C_{nom}">
<bpmndi:BPMNShape id="P_{nom}_di" bpmnElement="P_{nom}" isHorizontal="true"><dc:Bounds x="{X0}" y="0" width="{largeur}" height="{hauteur}"/></bpmndi:BPMNShape>
{chr(10).join(di)}
</bpmndi:BPMNPlane></bpmndi:BPMNDiagram>
</bpmn:definitions>
'''
    (ICI / sortie).write_text(xml, encoding="utf-8")
    print(sortie, len(noeuds), "éléments,", len(flux), "flux")


# ---------------------------------------------------------------- clôture actuelle (manuelle)
COMPTA, CDG, DIR, ROBOT = "Comptables des 3 sociétés", "Contrôleur de gestion", "Direction financière", "Robot (Power Automate Desktop)"
construire(
    "cloture_actuelle", "Clôture mensuelle actuelle (manuelle) : J+1 à J+8",
    [COMPTA, CDG, DIR],
    [("s", "startEvent", "Fin du mois", COMPTA, 0),
     ("saisir", "userTask", "Passer les dernières écritures", COMPTA, 1),
     ("exporter", "userTask", "Exporter le FEC et l'envoyer par mail", COMPTA, 2),
     ("collecter", "userTask", "Collecter les 3 FEC (0,5 j + relances)", CDG, 3),
     ("g_recus", "exclusiveGateway", "Les 3 reçus ?", CDG, 4),
     ("relancer", "sendTask", "Relancer par mail", COMPTA, 4),
     ("verifier", "userTask", "Contrôler les balances à la main (1 j)", CDG, 5),
     ("g_anom", "exclusiveGateway", "Anomalie ?", CDG, 6),
     ("corriger", "userTask", "Corriger et réexporter", COMPTA, 6),
     ("pointer", "userTask", "Pointer l'intragroupe ligne à ligne (1 j)", CDG, 7),
     ("g_ig", "exclusiveGateway", "Écart intragroupe ?", CDG, 8),
     ("arbitrer", "userTask", "Arbitrer l'écart avec les 2 sociétés", COMPTA, 8),
     ("consolider", "userTask", "Consolider par copier-coller (0,5 j)", CDG, 9),
     ("pack", "userTask", "Construire le pack (1 j)", CDG, 10),
     ("lire", "userTask", "Lire le pack", DIR, 11),
     ("g_q", "exclusiveGateway", "Questions ?", DIR, 12),
     ("repondre", "userTask", "Rechercher et répondre", CDG, 12),
     ("fin", "endEvent", "Clôture validée", DIR, 13)],
    [("s", "saisir", ""), ("saisir", "exporter", ""), ("exporter", "collecter", ""), ("collecter", "g_recus", ""),
     ("g_recus", "relancer", "non"), ("relancer", "collecter", ""), ("g_recus", "verifier", "oui"),
     ("verifier", "g_anom", ""), ("g_anom", "corriger", "oui"), ("corriger", "collecter", ""),
     ("g_anom", "pointer", "non"), ("pointer", "g_ig", ""), ("g_ig", "arbitrer", "oui"), ("arbitrer", "pointer", ""),
     ("g_ig", "consolider", "non"), ("consolider", "pack", ""), ("pack", "lire", ""), ("lire", "g_q", ""),
     ("g_q", "repondre", "oui"), ("repondre", "lire", ""), ("g_q", "fin", "non")],
    [],
    "cloture_actuelle.bpmn")

# ---------------------------------------------------------------- clôture cible (automatisée)
construire(
    "cloture_cible", "Clôture mensuelle cible (automatisée) : J+1 à J+3",
    [COMPTA, ROBOT, CDG, DIR],
    [("s", "startEvent", "Fin du mois", COMPTA, 0),
     ("saisir", "userTask", "Passer les dernières écritures", COMPTA, 1),
     ("deposer", "userTask", "Déposer le FEC dans le dossier de clôture", COMPTA, 2),
     ("t", "intermediateCatchEvent", "⏱ J+1, 8 h", ROBOT, 2),
     ("presence", "serviceTask", "Vérifier la présence des 3 FEC", ROBOT, 3),
     ("g_complet", "exclusiveGateway", "Complet ?", ROBOT, 4),
     ("notifier_f", "sendTask", "Notifier les sociétés en retard", COMPTA, 4),
     ("controles", "serviceTask", "Passer les 8 contrôles (2 min)", ROBOT, 5),
     ("g_bloq", "exclusiveGateway", "Contrôle bloquant ?", ROBOT, 6),
     ("analyser", "userTask", "Analyser le rapport d'anomalies", CDG, 6),
     ("corriger", "userTask", "Corriger et redéposer", COMPTA, 7),
     ("consolider", "serviceTask", "Consolider, éliminer l'intragroupe (1 min)", ROBOT, 8),
     ("pack", "serviceTask", "Produire le pack PDF et la check-list", ROBOT, 9),
     ("relire", "userTask", "Commenter les écarts et valider (0,5 j)", CDG, 10),
     ("lire", "userTask", "Lire le pack", DIR, 11),
     ("fin", "endEvent", "Clôture validée", DIR, 12)],
    [("s", "saisir", ""), ("saisir", "deposer", ""), ("deposer", "t", ""), ("t", "presence", ""), ("presence", "g_complet", ""),
     ("g_complet", "notifier_f", "non"), ("notifier_f", "presence", ""), ("g_complet", "controles", "oui"),
     ("controles", "g_bloq", ""), ("g_bloq", "analyser", "oui"), ("analyser", "corriger", ""),
     ("corriger", "presence", ""), ("g_bloq", "consolider", "non"), ("consolider", "pack", ""),
     ("pack", "relire", ""), ("relire", "lire", ""), ("lire", "fin", "")],
    [],
    "cloture_cible.bpmn")
