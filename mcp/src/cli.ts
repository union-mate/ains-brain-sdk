#!/usr/bin/env node
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { createAinsBrainMcpServer } from "./index.js";

const server = createAinsBrainMcpServer();
const transport = new StdioServerTransport();

await server.connect(transport);
