setlocal
call ../env.bat
set QUARKUS_OTEL_SDK_DISABLED=true
call mvn clean install -U
::call mvn quarkus:dev -Ddebug=5197
call java -jar target/quarkus-app/quarkus-run.jar
endlocal