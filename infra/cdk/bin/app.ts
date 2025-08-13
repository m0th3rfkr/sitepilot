#!/usr/bin/env node
import 'source-map-support/register';
import * as cdk from 'aws-cdk-lib';
import { NetworkStack } from '../lib/network-stack';
import { DataStack } from '../lib/data-stack';
import { IdentityStack } from '../lib/identity-stack';
import { ComputeStack } from '../lib/compute-stack';
import { EdgeStack } from '../lib/edge-stack';
import { BedrockStack } from '../lib/bedrock-stack';
import { PreviewStack } from '../lib/preview-stack';

const app = new cdk.App();

const network = new NetworkStack(app, 'SitePilot-NetworkStack', {});
const data = new DataStack(app, 'SitePilot-DataStack', { vpc: network.vpc });
const identity = new IdentityStack(app, 'SitePilot-IdentityStack', {});
const bedrock = new BedrockStack(app, 'SitePilot-BedrockStack', {});
const compute = new ComputeStack(app, 'SitePilot-ComputeStack', {
  vpc: network.vpc,
  artifactsBucket: data.artifactsBucket,
  eventsTable: data.eventsTable,
  secrets: data.secrets,
  bedrockGuardrailId: bedrock.guardrailId,
});
new EdgeStack(app, 'SitePilot-EdgeStack', {
  artifactsBucket: data.artifactsBucket,
});
new PreviewStack(app, 'SitePilot-PreviewStack', {
  vpc: network.vpc,
  artifactsBucket: data.artifactsBucket,
});
