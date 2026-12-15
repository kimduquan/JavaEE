. ../env.sh ../
IMAGE="epf/epf-agent:1.0.0"
docker build -t "$IMAGE" .
#docker tag "$IMAGE" "$EPF_CLUSTER_IMAGE_REGISTRY/$IMAGE"
#docker push "$EPF_CLUSTER_IMAGE_REGISTRY/$IMAGE"
mvn clean install -U -Dquarkus.native.container-build=false -Dquarkus.container-image.build=false -Dquarkus.container-image.push=true -Dquarkus.container-image.insecure=true "-Dquarkus.container-image.registry=$EPF_CLUSTER_IMAGE_REGISTRY" -P native