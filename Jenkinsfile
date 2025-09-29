pipeline {
    agent any

    environment {
        ENV_FILE = '/home/ec2-user/nvd_etl/.env'  // path to your env file
    }

    stages {
        stage('Checkout Code') {
            steps {
                // Clone the repo
                sh 'git clone https://github.com/YeeshuPushparag/nvd_etl_with_jenkins.git /home/ec2-user/nvd_etl'
            }
        }

        stage('Build & Run Docker') {
            steps {
                script {
                    // Build Docker image
                    docker.build('nvd-etl:latest', '/home/ec2-user/nvd_etl')

                    // Run container with env vars loaded from .env
                    docker.image('nvd-etl:latest').inside("-v /home/ec2-user/nvd_etl:/app --env-file ${ENV_FILE}") {
                        sh '''
                        cd /app
                        pip install --upgrade pip
                        pip install -r requirements.txt
                        
                        # Run ETL scripts
                        python etl_historical.py
                        python etl_daily.py
                        '''
                    }
                }
            }
        }
    }

    post {
        success {
            echo 'ETL Pipeline completed successfully!'
        }
        failure {
            echo 'ETL Pipeline failed! Check logs.'
        }
    }
}
