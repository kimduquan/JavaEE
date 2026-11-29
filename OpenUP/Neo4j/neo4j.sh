. ../env.sh ../
#../registry.sh docker.io "bitnamilegacy/neo4j:5.26.11-debian-12-r0"
../secret.sh neo4j
$helm upgrade --install neo4j oci://registry-1.docker.io/bitnamicharts/neo4j --version 0.4.14 --wait -f values-neo4j.yaml \
	--set "global.defaultStorageClass=ceph-block"
$kubectl apply -f service-export.yaml