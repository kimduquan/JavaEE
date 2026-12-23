export USER_DIR=~/
export SOURCE_DIR=~/git/JavaEE/OpenUP
export ODOO_SOURCE_DIR=~/git/bitnami/containers/bitnami/odoo/20/debian-12
export JAVA_HOME=~/jdk-21.0.13.1+2
export MAVEN_HOME=~/apache-maven-3.10.2/bin
export PATH=$MAVEN_HOME:$PATH
export DOCKER_BUILDKIT=1
export EPF_CLUSTER_KUBE_CONFIG=/home/kimduquan/epf-cluster.kubeconfig
export EPF_CLUSTER_SSH_KEY=/home/kimduquan/epf-cluster-ssh-key
export EPF_CLUSTER_CERT=/home/kimduquan/localhost.direct.SS.crt
export EPF_CLUSTER_CERT_KEY=/home/kimduquan/localhost.direct.SS.key
export EPF_CLUSTER_CONTROL_PLANE_IP=192.168.1.6
export EPF_CLUSTER_WORKER_IP=192.168.1.7
export EPF_CLUSTER_IMAGE_REGISTRY="$EPF_CLUSTER_CONTROL_PLANE_IP:32000"
export EPF_MANAGEMENT_KUBE_CONFIG=/home/kimduquan/epf-management.kubeconfig
export SECRET_DIR="/home/kimduquan/.secret"
if [ -z "$DEPLOYMENT" ]; then
	export DEPLOYMENT=dev
fi
ENV_DIR="$1"
if [ -z "$ENV_DIR" ]; then
	:
else
	. "${ENV_DIR}prod-env.sh"
	. "${ENV_DIR}stage-env.sh"
	. "${ENV_DIR}dev-env.sh"
	. "${ENV_DIR}mgmt-env.sh"
fi
export REALM_NAME=$DEV_REALM_NAME
export DOMAIN=$DEV_DOMAIN
export AUTH_DOMAIN=$DEV_AUTH_DOMAIN
export WEBAPP_DOMAIN=$DEV_WEBAPP_DOMAIN
export STORAGE_DOMAIN=$DEV_STORAGE_DOMAIN
export ERP_DOMAIN=$DEV_ERP_DOMAIN
export ACP_DOMAIN=$DEV_ACP_DOMAIN
export AGENT_DOMAIN=$DEV_AGENT_DOMAIN
export NAMESPACE=$DEV_NAMESPACE
export GATEWAY_IP=$DEV_GATEWAY_IP
export ROOT_EMAIL=$PRODUCTION_ROOT_EMAIL
export EMAIL_PORT=587
export DEPLOYMENT_POSTFIX=$DEV_DEPLOYMENT_POSTFIX
export PUBLIC_IP=$DEV_PUBLIC_IP
export REDIS_DATABASE=$DEV_REDIS_DATABASE
if [ "$DEPLOYMENT" = "production" ]; then
    export PUBLIC_IP=$PRODUCTION_PUBLIC_IP
    export DOMAIN=$PRODUCTION_DOMAIN
    export GATEWAY_IP=$PRODUCTION_GATEWAY_IP
    export AUTH_DOMAIN=$PRODUCTION_AUTH_DOMAIN
    export WEBAPP_DOMAIN=$PRODUCTION_WEBAPP_DOMAIN
    export STORAGE_DOMAIN=$PRODUCTION_STORAGE_DOMAIN
    export ERP_DOMAIN=$PRODUCTION_ERP_DOMAIN
    export ACP_DOMAIN=$PRODUCTION_ACP_DOMAIN
    export AGENT_DOMAIN=$PRODUCTION_AGENT_DOMAIN
    export NAMESPACE=$PRODUCTION_NAMESPACE
    export DEPLOYMENT_POSTFIX=$PRODUCTION_DEPLOYMENT_POSTFIX
    export REALM_NAME=$PRODUCTION_REALM_NAME
    export REDIS_DATABASE=$PRODUCTION_REDIS_DATABASE
elif [ "$DEPLOYMENT" = "staging" ]; then
    export PUBLIC_IP=$STAGING_PUBLIC_IP
    export DOMAIN=$STAGING_DOMAIN
    export GATEWAY_IP=$STAGING_GATEWAY_IP
    export AUTH_DOMAIN=$STAGING_AUTH_DOMAIN
    export WEBAPP_DOMAIN=$STAGING_WEBAPP_DOMAIN
    export STORAGE_DOMAIN=$STAGING_STORAGE_DOMAIN
    export ERP_DOMAIN=$STAGING_ERP_DOMAIN
    export ACP_DOMAIN=$STAGING_ACP_DOMAIN
    export AGENT_DOMAIN=$STAGING_AGENT_DOMAIN
    export NAMESPACE=$STAGING_NAMESPACE
    export DEPLOYMENT_POSTFIX=$STAGING_DEPLOYMENT_POSTFIX
    export REALM_NAME=$STAGING_REALM_NAME
    export REDIS_DATABASE=$STAGING_REDIS_DATABASE
elif [ "$DEPLOYMENT" = "management" ]; then
    export PUBLIC_IP=$MANAGEMENT_PUBLIC_IP
    export DOMAIN=$MANAGEMENT_DOMAIN
    export AUTH_DOMAIN=
    export WEBAPP_DOMAIN=
    export STORAGE_DOMAIN=
    export ERP_DOMAIN=
    export ACP_DOMAIN=
    export AGENT_DOMAIN=
    export NAMESPACE=$MANAGEMENT_NAMESPACE
    export DEPLOYMENT_POSTFIX=$MANAGEMENT_DEPLOYMENT_POSTFIX
    export REALM_NAME=$MANAGEMENT_REALM_NAME
    export REDIS_DATABASE=$MANAGEMENT_REDIS_DATABASE
fi
if [ -z "$K8S_ENV" ]; then
    export kubectl=kubectl
    export helm=helm
elif [ "$K8S_ENV" = "microk8s" ]; then
    export kubectl="sudo microk8s kubectl"
    export helm="sudo microk8s helm"
elif [ "$K8S_ENV" = "k8s" ]; then
    export kubectl="sudo k8s kubectl"
    export helm="sudo k8s helm"
elif [ "$K8S_ENV" = "epf-cluster" ]; then
    export kubectl="sudo microk8s kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG"
    export helm="sudo microk8s helm --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG"
fi