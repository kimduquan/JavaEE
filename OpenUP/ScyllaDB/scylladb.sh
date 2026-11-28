. ../env.sh ../
../registry.sh docker.io "bitnami/scylladb:2025.2.2-debian-12-r2"
../registry.sh docker.io "bitnami/os-shell:12-debian-12-r51"
../secret.sh scylladb
$kubectl create cm scylladb --from-file=scylla.yaml
$helm upgrade --install scylladb oci://registry-1.docker.io/bitnamicharts/scylladb --version 5.0.6 -f values-scylladb.yaml --wait \
	--set "global.imageRegistry=$EPF_CLUSTER_IMAGE_REGISTRY" \
	--set "global.defaultStorageClass=ceph-rbd" \
	--set "existingConfiguration=scylladb"