pipeline {
    agent any

    environment {
        // AWS Credentials
        AWS_ACCESS_KEY_ID     = credentials('aws-access-key-id')
        AWS_SECRET_ACCESS_KEY = credentials('aws-secret-access-key')
        AWS_REGION            = 'ap-south-1'
        S3_BUCKET             = 'nvd-bucket-pushparag'
        S3_PREFIX             = 'etl/nvd'

        // NVD API Key
        NVD_API_KEY           = credentials('nvd-api-key')

        // Snowflake Credentials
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

        stage('Build Docker Image') {
            steps {
                sh '''
                docker build -t nvd-etl .
                '''
            }
        }

        stage('Run ETL Container') {
            steps {
                sh '''
                # Run container, execute historical and daily ETL scripts sequentially
                docker run --rm \
                    -e AWS_ACCESS_KEY_ID=$AWS_ACCESS_KEY_ID \
                    -e AWS_SECRET_ACCESS_KEY=$AWS_SECRET_ACCESS_KEY \
                    -e AWS_REGION=$AWS_REGION \
                    -e S3_BUCKET=$S3_BUCKET \
                    -e S3_PREFIX=$S3_PREFIX \
                    -e NVD_API_KEY=$NVD_API_KEY \
                    -e SNOWFLAKE_USER=$SNOWFLAKE_USER \
                    -e SNOWFLAKE_PASSWORD=$SNOWFLAKE_PASSWORD \
                    -e SNOWFLAKE_ACCOUNT=$SNOWFLAKE_ACCOUNT \
                    -e SNOWFLAKE_WAREHOUSE=$SNOWFLAKE_WAREHOUSE \
                    -e SNOWFLAKE_DATABASE=$SNOWFLAKE_DATABASE \
                    -e SNOWFLAKE_SCHEMA=$SNOWFLAKE_SCHEMA \
                    -e SNOWFLAKE_TABLE=$SNOWFLAKE_TABLE \
                    nvd-etl
                '''
            }
        }

        stage('Verify') {
            steps {
                echo "ETL Pipeline executed successfully."
            }
        }
    }

    post {
        success {
            echo "Pipeline completed successfully."
        }
        failure {
            echo "Pipeline failed. Check logs for details."
        }
    }
}
