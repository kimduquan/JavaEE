. ../env.sh ../
$helm upgrade --install mongodb oci://registry-1.docker.io/bitnamicharts/mongodb --version 20.0.23 -f values-mongodb.yaml --wait