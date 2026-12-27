FROM eclipse-temurin:21-jdk-alpine AS backend-deps

RUN apk add --no-cache maven

ENV MAVEN_OPTS="-Xmx512m"
WORKDIR /opt/backend

COPY workspace/backend/pom.xml ./pom.xml
RUN mkdir -p src/main/java/port/customs src/test/java/port/customs && \
    printf 'package port.customs;\npublic final class StubMain {\n    public static void main(String[] args) {}\n}\n' > src/main/java/port/customs/StubMain.java && \
    printf 'package port.customs;\nimport org.junit.jupiter.api.Test;\nclass StubTest {\n    @Test void ok() {}\n}\n' > src/test/java/port/customs/StubTest.java && \
    mvn -B package && \
    rm -rf src target

FROM backend-deps AS backend-build

COPY workspace/backend/src ./src
RUN mvn -o -B package

FROM eclipse-temurin:21-jre-alpine AS runtime

RUN apk add --no-cache curl
WORKDIR /app
COPY --from=backend-build /opt/backend/target/port-customs-api.jar /app/app.jar

EXPOSE 8080
ENTRYPOINT ["java", "-Xmx512m", "-jar", "/app/app.jar"]
