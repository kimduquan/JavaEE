setlocal
call ../env.bat
set QUARKUS_OTEL_SDK_DISABLED=true
call mvn clean install -U
call mvn quarkus:dev -Ddebug=5197
endlocal