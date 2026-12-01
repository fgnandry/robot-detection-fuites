# Détection brute renvoyée par la caméra acoustique (avant tri).
# header.frame_id = repère de la caméra acoustique (ex. acoustic_camera_link)
std_msgs/Header header
string inspection_point     # nom du point d'inspection où la mesure a été faite
float64 azimuth_rad         # direction horizontale de la source dans le repère caméra (+ = vers la gauche)
float64 elevation_rad       # direction verticale (+ = vers le haut)
float64 distance_m          # distance estimée ; 0 = inconnue
float64 frequency_khz       # fréquence dominante du signal
float64 sound_level_db      # niveau sonore mesuré
float64 flow_l_min          # débit de fuite estimé par la caméra ; 0 = non estimé
float64 confidence          # confiance de 0 à 1
string image_path           # photo/image acoustique enregistrée
