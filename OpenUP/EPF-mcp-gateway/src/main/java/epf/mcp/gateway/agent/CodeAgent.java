package epf.mcp.gateway.agent;

import epf.mcp.gateway.agent.util.PromptUtil;
import epf.naming.Naming;
import io.quarkiverse.mcp.server.McpServer;
import io.quarkiverse.mcp.server.MetaField;
import io.quarkiverse.mcp.server.Prompt;
import io.quarkiverse.mcp.server.PromptMessage;
import io.smallrye.common.annotation.RunOnVirtualThread;
import jakarta.enterprise.context.ApplicationScoped;

@ApplicationScoped
public class CodeAgent {
	
	@McpServer(Naming.Agent.CODE)
	@Prompt(name = Naming.Agent.Code.PLAN, title="Plan", description="")
	@MetaField(name = Naming.Agent.SUPERVISOR, value = Naming.Agent.CODE)
	@RunOnVirtualThread
	PromptMessage getPlanPrompt() throws Exception {
		return PromptUtil.readPrompt(Naming.Agent.CODE, Naming.Agent.Code.PLAN);
	}
	
	@McpServer(Naming.Agent.CODE)
	@Prompt(name = Naming.Agent.Code.BUILD, title="Build", description="")
	@MetaField(name = Naming.Agent.SUPERVISOR, value = Naming.Agent.CODE)
	@RunOnVirtualThread
	PromptMessage getBuildPrompt() throws Exception {
		return PromptUtil.readPrompt(Naming.Agent.CODE, Naming.Agent.Code.BUILD);
	}
	
	@McpServer(Naming.Agent.CODE)
	@Prompt(name = Naming.Agent.CODE, title="Code", description="")
	@MetaField(name = Naming.Agent.TYPE, value = Naming.Agent.SUPERVISOR)
	@RunOnVirtualThread
	PromptMessage getCodePrompt() throws Exception {
		return PromptUtil.readPrompt(Naming.Agent.CODE, Naming.Agent.CODE);
	}
}
