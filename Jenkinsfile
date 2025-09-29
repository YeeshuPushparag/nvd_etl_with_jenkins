pipeline {
    agent {
        dockerContainer {
            image 'python:3.9-slim'
            args '-v /var/run/docker.sock:/var/run/docker.sock'
        }
    }

    environment {
        // Set environment variables directly here or use Jenkins credentials
        AWS_ACCESS_KEY_ID     = credentials('aws-access-key-id')
        AWS_SECRET_ACCESS_KEY = credentials('aws-secret-access-key')
        AWS_REGION            = 'ap-south-1'
        S3_BUCKET             = 'nvd-bucket-pushparag'
        S3_PREFIX             = 'etl/nvd'

        NVD_API_KEY           = credentials('nvd-api-key')

        SNOWFLAKE_USER        = credentials('snowflake-user')
        SNOWFLAKE_PASSWORD    = credentials('snowflake-password')
        SNOWFLAKE_ACCOUNT     = credentials('snowflake-account')
        SNOWFLAKE_WAREHOUSE   = 'MY_WH'
        SNOWFLAKE_DATABASE    = 'NVD_DB'
        SNOWFLAKE_SCHEMA      = 'NVD_SCHEMA'
        SNOWFLAKE_TABLE       = 'NVD_TABLE'
    }

    stages {
        stage('Checkout Code') {
            steps {
                git branch: 'main', url: 'https://github.com/YeeshuPushparag/nvd_etl_with_jenkins.git'
            }
        }

        stage('Install Dependencies') {
            steps {
                sh '''
                    pip install --upgrade pip
                    pip install -r requirements.txt
                '''
            }
        }

        stage('Run Historical ETL') {
            steps {
                sh 'python etl_historical.py'
            }
        }

        stage('Run Daily ETL') {
            steps {
                sh 'python etl_daily.py'
            }
        }

        stage('Verify') {
            steps {
                echo "ETL Pipeline ran successfully."
            }
        }
    }

    post {
        success {
            echo "Pipeline completed successfully."
        }
        failure {
            echo "Pipeline failed. Check logs."
        }
    }
}
