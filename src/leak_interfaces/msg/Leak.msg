# Fuite confirmée, positionnée sur le plan (repère map).
string id                   # identifiant stable, ex. L-0001
string inspection_point
geometry_msgs/Point position
float64 flow_l_min
float64 confidence
string image_path
uint32 times_seen           # nombre de détections fusionnées dans cette fuite
bool is_new                 # true à la première détection
