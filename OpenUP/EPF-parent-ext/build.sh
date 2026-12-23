. ../env.sh ../

cd ../

cd EPF-agent
./build.sh
cd ../

cd EPF-cache
./build.sh
cd ../

cd EPF-concurrent
./build.sh
cd ../

cd EPF-config
./build.sh
cd ../

cd EPF-event
./build.sh
cd ../

cd EPF-file
./build.sh
cd ../

cd EPF-gateway
./build.sh
cd ../

cd EPF-lang
./build.sh
cd ../

cd EPF-logging
./build.sh
cd ../

cd EPF-management
./build.sh
cd ../

cd EPF-mcp-gateway
./build.sh
cd ../

cd EPF-messaging
./build.sh
cd ../

cd EPF-net
./build.sh
cd ../

cd EPF-persistence
./build.sh
cd ../

cd EPF-query
./build.sh
cd ../

cd EPF-registry
./build.sh
cd ../

cd EPF-search
./build.sh
cd ../

cd EPF-transaction
git clean -f -d
./build.sh
cd ../

cd EPF-workflow-management
./build.sh
cd ../

cd EPF-workflow-v1
./build.sh
cd ../