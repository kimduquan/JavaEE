. ../env.sh ../
cd ../

cd Keycloak
./keycloak.sh
cd ../

cd Gitea
./gitea.sh "init"
cd ../

cd NGINX
./nginx.sh "init"
./nginx.sh
cd ../

