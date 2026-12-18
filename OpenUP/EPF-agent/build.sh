. ../env.sh ../
IMAGE="epf/epf-agent:1.0.0"
docker build -t "$IMAGE" .
docker tag "$IMAGE" "$EPF_CLUSTER_IMAGE_REGISTRY/$IMAGE"
docker push "$EPF_CLUSTER_IMAGE_REGISTRY/$IMAGE"
mvn clean package -U "-Dquarkus.container-image.registry=$EPF_CLUSTER_IMAGE_REGISTRY" \
	"-Dproduction.agent.domain=$PRODUCTION_AGENT_DOMAIN" \
	"-Dstaging.agent.domain=$STAGING_AGENT_DOMAIN" \
	"-Ddev.agent.domain=$DEV_AGENT_DOMAIN"