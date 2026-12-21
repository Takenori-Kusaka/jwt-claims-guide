# How the throw-away protocol mapper of measure_mappers.py was built (PR #122). Not run by CI.
# /w/kclib: the jars of /opt/keycloak/lib/lib/main copied out of quay.io/keycloak/keycloak:26.8.0 (docker cp)
# /w/spi/src/jcg/ThrowingMapper.java: this directory's ThrowingMapper.java
#   docker run --rm -v <dir>:/w eclipse-temurin:21-jdk sh /w/spi/build.sh
set -e
cd /w/spi
rm -rf classes && mkdir -p classes/META-INF/services
javac -proc:none --release 21 -cp "/w/kclib/*" -d classes src/jcg/ThrowingMapper.java
echo "jcg.ThrowingMapper" > classes/META-INF/services/org.keycloak.protocol.ProtocolMapper
jar cf /w/out/jcg-throwing-mapper.jar -C classes .
jar tf /w/out/jcg-throwing-mapper.jar
