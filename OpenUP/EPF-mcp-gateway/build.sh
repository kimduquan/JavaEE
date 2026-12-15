. ../env.sh ../
mvn clean install -U -Dquarkus.native.container-build=true -Dquarkus.container-image.build=true -Dquarkus.container-image.push=true -Dquarkus.container-image.insecure=true "-Dquarkus.container-image.registry=$EPF_CLUSTER_IMAGE_REGISTRY" -P native
mvn clean package -U "-Dquarkus.container-image.registry=$EPF_CLUSTER_IMAGE_REGISTRY"