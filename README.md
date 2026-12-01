# Robot de détection de fuites d'air comprimé

Robot mobile autonome qui fait une ronde dans une zone de l'usine, s'arrête à
des points d'inspection, balaie les réseaux d'air comprimé avec une **caméra
acoustique** montée sur une tourelle, puis produit un **rapport chiffré en €/an**
des fuites trouvées.

Logiciel : **ROS 2 Jazzy** (Ubuntu 24.04), **Nav2**, **Gazebo Harmonic**, Python.

> ⚠️ **Sécurité :** ce robot n'est **pas** conçu pour les zones ATEX. Les fonctions
> de sécurité des personnes (arrêt d'urgence câblé, scanner laser de sécurité
> certifié) doivent être **matérielles** et ne pas dépendre de ce logiciel
> (ISO 3691-4).

## Fonctionnement d'une ronde

```
 leak_mission (patrol)
   │  pour chaque point d'inspection :
   │    1. Nav2 : aller au point
   │    2. service /inspect ─────────► leak_inspection
   │                                    balayage pan/tilt + caméra acoustique
   │                                    │ /leak_detections (direction, débit…)
   │                                    ▼
   │                                  leak_detection
   │                                    tri (confiance, 25–80 kHz)
   │                                    position sur la carte (TF)
   │                                    regroupement des doublons
   │                                    │ /leaks
   │                                    ▼
   │  3. service /generate_report ──► leak_reporting
   │                                    base SQLite + coût €/an + rapport HTML
   ▼
 retour à la station de charge
```

## Paquets

| Paquet | Rôle |
|---|---|
| `leak_interfaces` | Messages (`LeakDetection`, `Leak`) et services (`Inspect`, `GenerateReport`) |
| `leak_robot_description` | Modèle du robot (URDF) : châssis, roues, LiDAR, mât, tourelle, caméra |
| `leak_robot_bringup` | Simulation Gazebo (monde `zone_usine.sdf`) et lancement des nœuds |
| `leak_robot_navigation` | Lancement de Nav2 / cartographie SLAM, cartes de la zone |
| `leak_mission` | Fichier de mission (points d'inspection) et programme de ronde |
| `leak_inspection` | Pilotage de la tourelle, interface caméra acoustique (simulée pour l'instant) |
| `leak_detection` | Tri des détections, positionnement sur la carte, dédoublonnage |
| `leak_reporting` | Historique des fuites, calcul du coût, rapport HTML |

## Installation

```bash
# ROS 2 Jazzy déjà installé : https://docs.ros.org/en/jazzy/Installation.html
sudo apt install ros-jazzy-navigation2 ros-jazzy-nav2-bringup ros-jazzy-slam-toolbox \
  ros-jazzy-ros-gz ros-jazzy-xacro ros-jazzy-robot-state-publisher ros-jazzy-tf2-geometry-msgs \
  ros-jazzy-teleop-twist-keyboard

git clone https://github.com/fgnandry/robot-detection-fuites.git
cd robot-detection-fuites
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths src --ignore-src -y
colcon build --symlink-install
source install/setup.bash
```

## Essai complet en simulation

Chaque commande dans un terminal séparé (après `source install/setup.bash`).

**1. Simulation**
```bash
ros2 launch leak_robot_bringup simulation.launch.py
```

**2. Cartographier la zone** (première fois seulement)
```bash
ros2 launch leak_robot_navigation navigation.launch.py slam:=True
ros2 run teleop_twist_keyboard teleop_twist_keyboard   # piloter le robot dans toute la zone
ros2 run nav2_map_server map_saver_cli -f src/leak_robot_navigation/maps/zone
colcon build --symlink-install   # pour installer la carte
```

**3. Navigation sur la carte**
```bash
ros2 launch leak_robot_navigation navigation.launch.py
```
Dans RViz, donner la position de départ avec « 2D Pose Estimate ».

**4. Nœuds d'inspection, de détection et de rapport**
```bash
ros2 launch leak_robot_bringup application.launch.py
```

**5. Lancer la ronde**
```bash
ros2 run leak_mission patrol
```
Le rapport est écrit dans `~/leak_robot_data/rapports/`.

## Tests

La logique métier (coût, base de données, dédoublonnage, mission, balayage)
ne dépend pas de ROS et se teste seule :

```bash
for p in leak_mission leak_inspection leak_detection leak_reporting; do
  (cd src/$p && python3 -m pytest -q test)
done
```

Ou avec ROS : `colcon test && colcon test-result --verbose`.

## Paramètres à adapter au site

- `src/leak_reporting/config/reporting.yaml` : heures sous pression par an,
  énergie spécifique des compresseurs (kWh/Nm³), prix du kWh, seuils de priorité.
- `src/leak_mission/config/mission_zone.yaml` : points d'inspection de la zone.
- `src/leak_robot_description/urdf/leak_robot.urdf.xacro` : dimensions du vrai châssis.
- `src/leak_robot_bringup/worlds/zone_usine.sdf` : plan simplifié de la zone réelle.

## Reste à faire

- [ ] Pilote de la **caméra acoustique réelle** (`VendorAcousticCamera` dans
      `leak_inspection/acoustic_camera.py`) avec le SDK du fabricant.
- [ ] Pilote de la **tourelle pan/tilt** réelle (`move_turret` dans `inspection_node.py`).
- [ ] Recharger les fuites connues au démarrage de `detection_node` pour garder
      les mêmes identifiants d'une ronde à l'autre.
- [ ] Copier et régler les paramètres Nav2 (rayon du robot, vitesses) dans
      `leak_robot_navigation`.
- [ ] Station de recharge et retour automatique quand la batterie est faible.
- [ ] Rondes programmées (nuit / week-end).
- [ ] Classement IA des vraies fuites et des autres bruits ultrasonores.
