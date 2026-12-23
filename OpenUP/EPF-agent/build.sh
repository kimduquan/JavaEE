. ../env.sh ../
IMAGE="epf/epf-agent:1.0.0"
docker build -t "$IMAGE" .
docker tag "$IMAGE" "$EPF_CLUSTER_IMAGE_REGISTRY/$IMAGE"
docker push "$EPF_CLUSTER_IMAGE_REGISTRY/$IMAGE"
mvn clean package -U "-Dquarkus.container-image.registry=$EPF_CLUSTER_IMAGE_REGISTRY" \
	"-Dhosts.prod=$PRODUCTION_AGENT_DOMAIN" \
	"-Dhosts.stage=$STAGING_AGENT_DOMAIN" \
	"-Dhosts.dev=$DEV_AGENT_DOMAIN"