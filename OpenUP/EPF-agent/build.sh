. ../env.sh ../
IMAGE="epf/epf-agent:1.0.0"
docker build -t "$IMAGE" .
docker tag "$IMAGE" "$EPF_CLUSTER_IMAGE_REGISTRY/$IMAGE"
docker push "$EPF_CLUSTER_IMAGE_REGISTRY/$IMAGE"
mvn clean package -U "-Dquarkus.container-image.registry=$EPF_CLUSTER_IMAGE_REGISTRY" "-Dquarkus.kubernetes.ingress.host=$PRODUCTION_AGENT_DOMAIN" "-Dquarkus.kubernetes.ingress.rules.0.host=$PRODUCTION_AGENT_DOMAIN" "-Dquarkus.kubernetes.ingress.rules.1.host=$STAGING_AGENT_DOMAIN" "-Dquarkus.kubernetes.ingress.rules.2.host=$DEV_AGENT_DOMAIN"