pipeline {
    agent any

    environment {
        // Sensitive credentials from Jenkins Credentials Manager
        AWS_ACCESS_KEY_ID     = credentials('aws-access-key-id')
        AWS_SECRET_ACCESS_KEY = credentials('aws-secret-access-key')
        NVD_API_KEY           = credentials('nvd-api-key')
        SNOWFLAKE_USER        = credentials('snowflake-user')
        SNOWFLAKE_PASSWORD    = credentials('snowflake-password')

        // Non-sensitive configuration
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
        stage('Checkout') {
            steps {
                git branch: 'main', url: 'git@github.com:YeeshuPushparag/nvd_etl_with_jenkins.git'
            }
        }

        stage('Build Docker Image') {
            steps {
                script {
                    docker.build('nvd-etl:latest')
                }
            }
        }

        stage('Run ETL Daily') {
            steps {
                script {
                    docker.image('nvd-etl:latest').inside {
                        sh 'python etl_daily.py'
                    }
                }
            }
        }
    }

    post {
        success {
            echo 'ETL Daily ran successfully!'
        }
        failure {
            echo 'ETL Daily failed! Check the logs.'
        }
        always {
            echo 'Pipeline finished.'
        }
    }
}
