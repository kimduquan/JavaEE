. ../env.sh ../
IMAGE="epf/epf-agent:1.0.0"
docker build -t "$IMAGE" .
docker tag "$IMAGE" "$EPF_CLUSTER_IMAGE_REGISTRY/$IMAGE"
docker push "$EPF_CLUSTER_IMAGE_REGISTRY/$IMAGE"
mvn clean package -U "-Dquarkus.container-image.registry=$EPF_CLUSTER_IMAGE_REGISTRY" \
	"-Depf-agent.hosts.prod=$PRODUCTION_AGENT_DOMAIN" \
	"-Depf-agent.hosts.stage=$STAGING_AGENT_DOMAIN" \
	"-Depf-agent.hosts.dev=$DEV_AGENT_DOMAIN"