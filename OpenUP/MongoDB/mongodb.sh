. ../env.sh ../
../secret.sh mongodb
$helm upgrade --install mongodb oci://registry-1.docker.io/bitnamicharts/mongodb --version 20.0.23 -f values-mongodb.yaml --wait \
	--set "global.defaultStorageClass=ceph-block" \
	--set "clusterDomain=epf-management.clusterset.local"
$kubectl apply -f service-export.yaml