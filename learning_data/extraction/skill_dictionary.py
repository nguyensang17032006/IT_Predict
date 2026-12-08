"""Independent extraction taxonomy; do not modify salary model features."""
import re
import unicodedata
GROUPS = '''Python|python3
Java
JavaScript|ECMAScript
TypeScript
C++
C#
Go|Golang
Rust|Rust programming
PHP
Ruby|Ruby on Rails
HTML|HTML5
CSS|CSS3
React|React.js|ReactJS
React Native
React Router
Angular|AngularJS
Vue|Vue.js|VueJS
Next.js|NextJS
Redux
Node.js|NodeJS
Express.js|ExpressJS
Spring|Spring Boot|Spring Framework
.NET|ASP.NET|dotnet
Flask
Django
FastAPI
NestJS
REST API|RESTful API|RESTful services
API|APIs
GraphQL
gRPC
Flutter
Dart
Kotlin
Swift
SwiftUI
Xcode
Android Development|Android app development
iOS Development|iOS app development
Mobile Development|mobile app development
Jetpack Compose
SQL
PostgreSQL|Postgres
MySQL
MongoDB
Redis
Database|databases|database design|database management
Linux|Ubuntu|Debian|CentOS
CLI|command line|command-line interface
Docker
Docker Compose
Kubernetes|K8s
Git
GitHub
GitLab
CI/CD|continuous integration|continuous delivery|continuous deployment
GitHub Actions
Jenkins
Terraform
Ansible
ArgoCD|Argo CD
Helm|Helm charts
AWS|Amazon Web Services
Azure|Microsoft Azure
GCP|Google Cloud Platform|Google Cloud
BigQuery
Cloud Computing
Serverless
CloudFormation
OpenStack
Pandas
NumPy
Power BI
Tableau
Data Analysis|data analytics
Data Visualization
Data Engineering
Data Warehouse|data warehousing
Data Modeling|dimensional modeling
ETL
Apache Spark|PySpark
Kafka|Apache Kafka
Airflow|Apache Airflow
dbt
LookML
Polars
Machine Learning
Deep Learning
Neural Networks|neural network
Logistic Regression
Regression Analysis
TensorFlow
PyTorch
Computer Vision
OpenCV
Object Detection
NLP|natural language processing
LLM|large language model|large language models|LLMs
RAG|retrieval augmented generation|retrieval-augmented generation
LangChain
Embedding|embeddings
Vector Database|vector databases
Weaviate
Multimodal Search
Generative AI|GenAI
Gemini
Vertex AI
Software Testing|test automation|automated testing
Unit Testing
Integration Testing
Selenium
Pytest
JUnit
Playwright
Cybersecurity|cyber security
Vulnerability Management
Network Security
Incident Response
Networking|computer networking
IAM|identity and access management
SIEM
Zero Trust
Intune
Software Architecture
System Design
Design Patterns
Microservices
Distributed Systems
Clean Architecture
DDD|domain-driven design
CQRS
Event-driven Architecture
DSA|data structures and algorithms|data structures|algorithms
Operating Systems|operating system
Programming
OOP|object-oriented programming
UI/UX|user experience design|UX design|UI design
Figma
Game Development
Unreal Engine
Unity|Unity game engine
DevOps
SRE|site reliability engineering
Statistics|statistical analysis
Probability
Monte Carlo
Data Imputation|missing data
Excel|Microsoft Excel
R|R programming|R language|RStudio
MATLAB
SPSS
Stata
SAS
Embedded Systems
Arduino
Raspberry Pi
Blockchain
Smart Contracts|smart contract
Solidity
Web3
Agile
Scrum
Dreamweaver
Refactoring
'''
GROUPS += """Electron
Svelte
Tailwind CSS
Bootstrap
Laravel
ASP.NET Core
Jakarta EE
Android SDK
Prompt Engineering
LlamaIndex
ChromaDB
Pinecone
WebDriver
Selenium Grid
Mockito
Cypress
SQL Joins|SQL joins
SQL Aggregation
Bash
Shell Scripting
GitLab CI/CD
Microsoft Entra ID|Entra ID
Cryptography
Windows Administration
Microsoft 365
Java Generics
SQL CASE|SQL CASE statements
"""
SKILLS = {p[0]:p for line in GROUPS.splitlines() if (p:=line.split('|')) and p[0]}
# Ambiguous ordinary words require specific aliases or context.
for key in ('Go','R','Rust','Ruby','Dart','Swift','React','Unity'):
    if key=='React': SKILLS[key]+=['react hooks','react components','with react','react development','learn react','react router']
    elif key=='Swift': SKILLS[key]+=['swift programming','swift language','swift 6','with swift','learn swift']
    elif key=='Dart': SKILLS[key]+=['dart programming','dart language','flutter and dart','with dart']
    if key in ('Go','R','Rust','Ruby','Dart','Swift','React','Unity'): SKILLS[key]=[a for a in SKILLS[key] if a!=key]
SKILLS['Unity']=['unity game engine','unity game development']
SKILLS['Rust']+=['learn rust','with rust','rust language']
SKILLS['Ruby']+=['ruby programming','learn ruby']
def normalize(text):
    return unicodedata.normalize('NFKC',str(text or '')).replace('’',"'")
SKILLS['React'] += ['React']
SKILLS['Dart'] += ['Dart']
SKILLS.update({"jQuery":["jquery"],"YAML":["yaml"],"SaltStack":["saltstack","automation with salt"],"Transformer Architecture":["transformer architecture","transformer models","transformer components"],"Attention Mechanism":["attention mechanisms","attention mechanism","self-attention","multi-head attention"],"Jinja2":["jinja2"],"Vulnerability Management":["vulnerability management","vulnerability scanning"],"Amazon EC2":["amazon ec2","ec2"],"Infrastructure as Code":["infrastructure-as-code","infrastructure as code"]})
lookup={a.casefold():k for k,aliases in SKILLS.items() for a in aliases}
# One compiled alternation, longest aliases first, avoids nested alias collisions.
PATTERN=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(a) for a in sorted(lookup,key=len,reverse=True))+r')(?!\w)',re.I)
def matches(text):
    return {lookup[m.group().casefold()] for m in PATTERN.finditer(normalize(text))}
