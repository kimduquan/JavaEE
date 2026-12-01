. ../env.sh ../
#../registry.sh docker.io "bitnamilegacy/scylladb:2025.2.2-debian-12-r2"
#../registry.sh docker.io "bitnamisecure/os-shell:latest"
../secret.sh scylladb
# https://github.com/scylladb/scylladb/blob/scylla-2026.4.0/conf/scylla.yaml
$kubectl create cm scylladb --from-file=scylladb.yaml
$helm upgrade --install scylladb oci://registry-1.docker.io/bitnamicharts/scylladb --version 5.0.6 -f values-scylladb.yaml --wait \
	--set "global.defaultStorageClass=ceph-block" \
	--set "existingConfiguration=scylladb"
$kubectl apply -f service-export.yaml