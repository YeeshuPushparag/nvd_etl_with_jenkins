pipeline {
    agent any

    environment {
        // Jenkins credentials (store these in Jenkins Credentials Manager)
        AWS_ACCESS_KEY_ID     = credentials('aws-access-key-id')
        AWS_SECRET_ACCESS_KEY = credentials('aws-secret-access-key')
        NVD_API_KEY           = credentials('nvd-api-key')
        SNOWFLAKE_USER        = credentials('snowflake-user')
        SNOWFLAKE_PASSWORD    = credentials('snowflake-password')

        // Static environment variables
        AWS_REGION            = 'ap-south-1'
        S3_BUCKET             = 'nvd-bucket-pushparag'
        S3_PREFIX             = 'etl/nvd'
        SNOWFLAKE_ACCOUNT     = 'xn28036.ap-southeast-1'
        SNOWFLAKE_WAREHOUSE   = 'MY_WH'
        SNOWFLAKE_DATABASE    = 'NVD_DB'
        SNOWFLAKE_SCHEMA      = 'NVD_SCHEMA'
        SNOWFLAKE_TABLE       = 'NVD_TABLE'
    }

    stages {
        stage('Checkout Code') {
            steps {
                // Clone the repository into the workspace
                checkout scm
                sh 'ls -la'  // Debug: see what files are present
            }
        }

        stage('Build Docker Image') {
            steps {
                script {
                    docker.build('nvd-etl:latest')
                }
            }
        }

        stage('Run Historical ETL') {
            steps {
                script {
                    docker.image('nvd-etl:latest').inside {
                        sh '''
                        # Export environment variables
                        export AWS_ACCESS_KEY_ID=${AWS_ACCESS_KEY_ID}
                        export AWS_SECRET_ACCESS_KEY=${AWS_SECRET_ACCESS_KEY}
                        export AWS_REGION=${AWS_REGION}
                        export S3_BUCKET=${S3_BUCKET}
                        export S3_PREFIX=${S3_PREFIX}
                        export NVD_API_KEY=${NVD_API_KEY}
                        export SNOWFLAKE_USER=${SNOWFLAKE_USER}
                        export SNOWFLAKE_PASSWORD=${SNOWFLAKE_PASSWORD}
                        export SNOWFLAKE_ACCOUNT=${SNOWFLAKE_ACCOUNT}
                        export SNOWFLAKE_WAREHOUSE=${SNOWFLAKE_WAREHOUSE}
                        export SNOWFLAKE_DATABASE=${SNOWFLAKE_DATABASE}
                        export SNOWFLAKE_SCHEMA=${SNOWFLAKE_SCHEMA}
                        export SNOWFLAKE_TABLE=${SNOWFLAKE_TABLE}

                        # Run historical ETL
                        python etl_historical.py
                        '''
                    }
                }
            }
        }

        stage('Run Daily ETL') {
            steps {
                script {
                    docker.image('nvd-etl:latest').inside {
                        sh '''
                        # Export environment variables
                        export AWS_ACCESS_KEY_ID=${AWS_ACCESS_KEY_ID}
                        export AWS_SECRET_ACCESS_KEY=${AWS_SECRET_ACCESS_KEY}
                        export AWS_REGION=${AWS_REGION}
                        export S3_BUCKET=${S3_BUCKET}
                        export S3_PREFIX=${S3_PREFIX}
                        export NVD_API_KEY=${NVD_API_KEY}
                        export SNOWFLAKE_USER=${SNOWFLAKE_USER}
                        export SNOWFLAKE_PASSWORD=${SNOWFLAKE_PASSWORD}
                        export SNOWFLAKE_ACCOUNT=${SNOWFLAKE_ACCOUNT}
                        export SNOWFLAKE_WAREHOUSE=${SNOWFLAKE_WAREHOUSE}
                        export SNOWFLAKE_DATABASE=${SNOWFLAKE_DATABASE}
                        export SNOWFLAKE_SCHEMA=${SNOWFLAKE_SCHEMA}
                        export SNOWFLAKE_TABLE=${SNOWFLAKE_TABLE}

                        # Run daily ETL
                        python etl_daily.py
                        '''
                    }
                }
            }
        }

        stage('Verify') {
            steps {
                sh 'echo "ETL Pipeline run completed successfully."'
            }
        }
    }

    post {
        always {
            sh 'echo "Cleaning up..."'
        }
        success {
            sh 'echo "ETL Pipeline executed successfully."'
        }
        failure {
            sh 'echo "ETL Pipeline failed. Check logs."'
        }
    }
}
