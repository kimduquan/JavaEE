. ../env.sh ../
cd ../

cd Keycloak
./keycloak.sh
cd ../

cd Gitea
./gitea.sh
cd ../

cd NGINX
./nginx.sh init
./nginx.sh
cd ../
