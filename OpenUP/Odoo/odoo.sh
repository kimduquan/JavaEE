. ../env.sh ../
IMAGE_REPOSITORY=bitnamilegacy/odoo
IMAGE_TAG="18.0.20250805-debian-12-r9"
../registry.sh docker.io "$IMAGE_REPOSITORY:$IMAGE_TAG"
../secret.sh odoo
MNGT_IP=$($kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG get svc -n kube-system --no-headers cilium-ingress | awk '{print $4}')
MNGT_HOST=$(echo "$MNGT_IP" | tr '.' '-')
MNGT_HOST="erp-$MNGT_HOST.nip.io"
PROD_HOST="*.$PRODUCTION_ERP_DOMAIN"
STAGE_HOST="*.$STAGING_ERP_DOMAIN"
DEV_HOST="*.$DEV_ERP_DOMAIN"
$helm --kubeconfig=${EPF_CLUSTER_KUBE_CONFIG} upgrade --install odoo oci://registry-1.docker.io/bitnamicharts/odoo --version 28.2.10 -f values-odoo.yaml --wait --timeout 20m \
	--set "image.registry=$EPF_CLUSTER_IMAGE_REGISTRY" \
	--set "image.repository=$IMAGE_REPOSITORY" \
	--set "image.tag=$IMAGE_TAG" \
	--set "global.defaultStorageClass=ceph-rbd" \
	--set "odooEmail=$ROOT_EMAIL" \
	--set "smtpUser=$ROOT_EMAIL" \
	--set "ingress.hostname=$MNGT_HOST" \
	--set "ingress.extraRules[0].host=$PROD_HOST" \
	--set "ingress.extraRules[1].host=$STAGE_HOST" \
	--set "ingress.extraRules[2].host=$DEV_HOST" \
#$helm --kubeconfig=${EPF_CLUSTER_KUBE_CONFIG} upgrade --install odoo oci://registry-1.docker.io/bitnamicharts/odoo --version 28.2.10 -f values-odoo.yaml --wait --wait-for-jobs --set externalDatabase.host=postgresql-primary --set externalDatabase.port=5432 --set externalDatabase.postgresqlPostgresUser=postgres --set externalDatabase.database=odoo_template --set externalDatabase.create=true --set loadDemoData=false --set persistence.resourcePolicy=""