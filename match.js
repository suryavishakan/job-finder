/* Keyword match scoring, shared by the job list and the resume tool. */
const SYN=[[/node\.?js/g,"nodejs"],[/next\.?js/g,"nextjs"],[/react\.?js/g,"react"],[/vue\.?js/g,"vue"],[/\.net/g,"dotnet"],[/postgres(ql)?/g,"postgresql"],
[/\bjs\b/g,"javascript"],[/\bk8s\b/g,"kubernetes"],[/\bgolang\b/g,"go"],[/\bml\b/g,"machine learning"],[/\bllms\b/g,"llm"],[/amazon web services/g,"aws"],
[/\brest(ful)? apis?\b/g,"rest api"],[/\bgen ?ai\b|generative ai/g,"genai"],[/databases/g,"database"],[/agents/g,"agent"],[/embeddings/g,"embedding"],[/\bci\/cd\b/g,"ci cd"],[/\//g," "]];
const PHRASES=["rest api","spring boot","github actions","machine learning","deep learning","natural language processing","prompt engineering","fine tuning","vector database","tool calling","distributed systems","system design","event driven","multi tenant","data pipelines","computer vision","forward deployed","customer facing","full stack","front end","back end","ci cd"];
const SINGLES=("python java javascript typescript go rust c++ c# ruby php scala kotlin swift sql nosql react angular vue nextjs nodejs dotnet html css sass tailwind redux webpack graphql grpc "+
"fastapi django flask spring express hibernate jpa maven gradle junit jest cypress selenium playwright pytest "+
"aws azure gcp docker kubernetes terraform ansible helm jenkins linux git "+
"postgresql mysql mongodb dynamodb redis elasticsearch kafka rabbitmq sqs sns s3 lambda ec2 ecs eks rds glue bigquery redshift snowflake databricks spark airflow oracle "+
"llm genai rag embedding agent agentic mcp pytorch tensorflow pandas numpy langchain openai vllm cuda mlops "+
"microservices saas rbac oauth jwt tdd agile scrum observability prometheus grafana datadog splunk etl").split(" ");
const SKILLSET=new Set([...PHRASES,...SINGLES]);
const STOP=new Set("a an the and or of to in for with on at by from as is are be been being this that these those we you our your will can must should would could have has had it its not but if so than then them they their there here who what when where which while about into over under more most such other any all each per via etc also able well within without including include use using used work working works team teams role job company candidate position responsibilities requirements qualifications preferred required plus strong experience years year knowledge skills ability build building develop development new help looking join great excellent good related across ensure support provide need needs like one two three highly high best make making take get gain part".split(" "));
function toks(s){s=s.toLowerCase();SYN.forEach(([a,b])=>s=s.replace(a,b));return s.split(/[^a-z0-9+#]+/).filter(Boolean)}
function pad(t){return " "+t.join(" ")+" "}
function keywords(jd){
  const t=toks(jd),str=pad(t),w=new Map(),count=x=>str.split(" "+x+" ").length-1;
  SKILLSET.forEach(k=>{const n=count(k);if(n)w.set(k,3+Math.min(n,3)-1)});
  const f=new Map();t.forEach(x=>{if(x.length>2&&!STOP.has(x)&&!/^\d+$/.test(x))f.set(x,(f.get(x)||0)+1)});
  f.forEach((n,x)=>{if(n>=3&&!w.has(x)&&![...w.keys()].some(k=>k.split(" ").includes(x)))w.set(x,Math.min(n,3))});
  return [...w].sort((a,b)=>b[1]-a[1]).slice(0,40);
}
function score(resume,kw){
  const r=pad(toks(resume));let tot=0,got=0;const have=[],miss=[];
  kw.forEach(([k,wt])=>{tot+=wt;if(r.includes(" "+k+" ")){got+=wt;have.push(k)}else miss.push(k)});
  return{pct:tot?Math.round(got/tot*100):0,have,miss};
}
