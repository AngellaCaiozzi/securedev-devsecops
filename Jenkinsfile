// Pipeline DevSecOps - SecureDev
// Etapas: trazabilidad -> build -> dependencias -> SAST -> pruebas -> imagen -> despliegue -> DAST (ZAP)
pipeline {
    agent any

    environment {
        APP_NAME = 'securedev-app'
        NETWORK  = 'devsecops'
        IMAGE    = "securedev-app:${BUILD_NUMBER}"
        ZAP_IMG  = 'ghcr.io/zaproxy/zaproxy:stable'
    }

    stages {

        stage('Trazabilidad') {
            steps {
                sh '''
                    mkdir -p reports
                    {
                      echo "Build:   #${BUILD_NUMBER}"
                      echo "Fecha:   $(date '+%Y-%m-%d %H:%M:%S')"
                      echo "Commit:  $(git rev-parse --short HEAD)"
                      echo "Autor:   $(git log -1 --pretty=format:'%an')"
                      echo "Mensaje: $(git log -1 --pretty=format:'%s')"
                    } > reports/trazabilidad.txt
                    cat reports/trazabilidad.txt
                '''
            }
        }

        stage('Build') {
            steps {
                sh '''
                    python3 -m venv venv
                    . venv/bin/activate
                    pip install --upgrade pip -q
                    pip install -r requirements.txt
                    pip install bandit pip-audit -q
                '''
            }
        }

        stage('Gestion de dependencias (pip-audit)') {
            steps {
                catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
                    sh '''
                        . venv/bin/activate
                        pip freeze > reports/dependencias-instaladas.txt
                        pip-audit -r requirements.txt --desc on > reports/pip-audit.txt 2>&1
                        rc=$?
                        cat reports/pip-audit.txt
                        exit $rc
                    '''
                }
            }
        }

        stage('SAST (Bandit)') {
            steps {
                catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
                    sh '''
                        . venv/bin/activate
                        bandit app.py -f html -o reports/bandit.html || true
                        bandit app.py -f txt -o reports/bandit.txt
                        rc=$?
                        cat reports/bandit.txt
                        exit $rc
                    '''
                }
            }
        }

        stage('Pruebas') {
            steps {
                sh '''
                    . venv/bin/activate
                    python -m unittest -v test_app.py > reports/pruebas.txt 2>&1
                    rc=$?
                    cat reports/pruebas.txt
                    exit $rc
                '''
            }
        }

        stage('Docker Build') {
            steps {
                sh 'docker build -t ${IMAGE} -t ${APP_NAME}:latest .'
            }
        }

        stage('Despliegue') {
            steps {
                sh '''
                    docker network create ${NETWORK} 2>/dev/null || true
                    docker network connect ${NETWORK} jenkins 2>/dev/null || true
                    docker rm -f ${APP_NAME} 2>/dev/null || true
                    docker run -d --name ${APP_NAME} --network ${NETWORK} -p 5000:5000 --restart unless-stopped ${IMAGE}

                    echo "Esperando que la app responda..."
                    for i in $(seq 1 30); do
                        if curl -fs http://${APP_NAME}:5000/ > /dev/null; then
                            echo "App desplegada y respondiendo"
                            exit 0
                        fi
                        sleep 2
                    done
                    echo "La app no respondio a tiempo"
                    docker logs ${APP_NAME}
                    exit 1
                '''
            }
        }

        stage('DAST (OWASP ZAP)') {
            steps {
                sh '''
                    docker volume create zap_reports > /dev/null
                    docker run --rm -u root -v zap_reports:/zap/wrk --entrypoint sh ${ZAP_IMG} \
                        -c "rm -f /zap/wrk/zap-report.* && chmod 777 /zap/wrk"
                    docker rm -f zap-scan 2>/dev/null || true

                    # Escaneo activo (full scan) contra la app desplegada.
                    # Se incluye ?input=test para que ZAP ataque ese parámetro.
                    docker run --name zap-scan --network ${NETWORK} \
                        -v zap_reports:/zap/wrk:rw ${ZAP_IMG} \
                        zap-full-scan.py -t "http://${APP_NAME}:5000/?input=test" \
                        -r zap-report.html -J zap-report.json -w zap-report.md \
                        -m 1 -I || true

                    docker cp zap-scan:/zap/wrk/zap-report.html reports/
                    docker cp zap-scan:/zap/wrk/zap-report.json reports/
                    docker cp zap-scan:/zap/wrk/zap-report.md reports/
                    docker rm -f zap-scan
                '''
                catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
                    sh '''
                        python3 scripts/zap_resumen.py reports/zap-report.json > reports/zap-resumen.txt 2>&1
                        rc=$?
                        cat reports/zap-resumen.txt
                        exit $rc
                    '''
                }
            }
        }
    }

    post {
        always {
            archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true, fingerprint: true
            publishHTML(target: [
                reportDir: 'reports',
                reportFiles: 'zap-report.html',
                reportName: 'OWASP ZAP',
                keepAll: true,
                alwaysLinkToLastBuild: true,
                allowMissing: true
            ])
        }
        success  { echo 'Pipeline OK: sin hallazgos que bloqueen' }
        unstable { echo 'Pipeline UNSTABLE: hay hallazgos de seguridad, revisar reports/' }
        failure  { echo 'Pipeline FAILED: revisar la etapa en rojo' }
    }
}
