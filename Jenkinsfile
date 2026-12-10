
pipeline {
    agent {
        label 'sp23-bcs-038'
    }

    options {
        skipDefaultCheckout(true)
        disableConcurrentBuilds()
    }

    triggers {
        pollSCM('H/5 * * * *')
    }

    stages {

        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Environment Check') {
            steps {
                echo "Job: ${env.JOB_NAME}"
                echo "Build Number: ${env.BUILD_NUMBER}"
                echo "Agent: ${env.NODE_NAME}"

                sh '''
                    node --version
                    npm --version
                    git --version
                '''
            }
        }

        stage('Install Dependencies') {
            steps {
                script {
                    env.INSTALL_EXIT_CODE = sh(
                        returnStatus: true,
                        script: 'cd server && npm ci'
                    ).toString()
                }
            }
        }

        stage('Test') {
            steps {
                script {
                    if (env.INSTALL_EXIT_CODE == '0') {
                        env.TEST_EXIT_CODE = sh(
                            returnStatus: true,
                            script: 'cd server && npm test -- --reporter=json --outputFile=test-results.json'
                        ).toString()
                    } else {
                        env.TEST_EXIT_CODE = '1'
                        echo 'Dependency installation failed. Tests cannot run.'
                    }
                }
            }
        }

        stage('Generate Report') {
    steps {
        script {
            env.GIT_COMMIT = sh(
                returnStdout: true,
                script: 'git rev-parse HEAD'
            ).trim()
        }

        withEnv([
            'GITHUB_REPOSITORY=ShahHumayun/assignment-submission-portal',
            "GITHUB_REF_NAME=${env.GIT_BRANCH ? env.GIT_BRANCH.replaceFirst('^origin/', '') : 'main'}",
            "GITHUB_SHA=${env.GIT_COMMIT}",
            "GITHUB_RUN_ID=${env.BUILD_TAG}",
            "GITHUB_RUN_NUMBER=${env.BUILD_NUMBER}"
        ]) {
            sh 'node scripts/build-report.mjs'
        }

        sh 'node scripts/job-summary.mjs'
    }
}

        stage('Archive Artifacts') {
            steps {
                archiveArtifacts(
                    artifacts: 'report/testreport.json,server/test-results.json',
                    allowEmptyArchive: true
                )
            }
        }

        stage('Send Report') {
            steps {
                script {
                    env.REPORT_SEND_EXIT_CODE = sh(
                        returnStatus: true,
                        script: '''
                            curl -4 -fS -X POST \
                              -H "Content-Type: application/json" \
                              --data-binary @report/testreport.json \
                              http://host.docker.internal:5001/report
                        '''
                    ).toString()
                }
            }
        }

        stage('Finalize Build') {
            steps {
                script {
                    if (env.INSTALL_EXIT_CODE != '0') {
                        error('Dependency installation failed.')
                    }

                    if (env.TEST_EXIT_CODE != '0') {
                        error('One or more tests failed.')
                    }

                    if (env.REPORT_SEND_EXIT_CODE != '0') {
                        error('Report delivery to Flask receiver failed.')
                    }

                    echo 'All tests passed and report delivered successfully.'
                }
            }
        }
    }

    post {
        always {
            echo "Pipeline completed: ${currentBuild.currentResult}"
        }
    }
}
