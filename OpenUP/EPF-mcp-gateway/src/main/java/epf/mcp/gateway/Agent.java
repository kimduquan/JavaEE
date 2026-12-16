package epf.mcp.gateway;

import java.nio.file.Files;
import java.nio.file.Path;
import epf.naming.Naming;
import io.quarkiverse.mcp.server.McpServer;
import io.quarkiverse.mcp.server.MetaField;
import io.quarkiverse.mcp.server.Prompt;
import io.quarkiverse.mcp.server.PromptMessage;
import io.smallrye.common.annotation.RunOnVirtualThread;
import jakarta.enterprise.context.ApplicationScoped;

@ApplicationScoped
public class Agent {
	
	private PromptMessage getPrompt(final String name) throws Exception {
		return PromptMessage.withAssistantRole(Files.readString(Path.of("", Naming.Agent.Prompt.PROMPT_DIR, name + Naming.Agent.Prompt.PROMPT_EXT)));
	}
	
	@McpServer(Naming.AGENT)
	@Prompt(name = Naming.Agent.PLAN, title="Plan", description="")
	@MetaField(name = Naming.Agent.SUPERVISOR, value = Naming.Agent.AUTO)
	@RunOnVirtualThread
	PromptMessage getPlanPrompt() throws Exception {
		return getPrompt(Naming.Agent.PLAN);
	}
	
	@McpServer(Naming.AGENT)
	@Prompt(name = Naming.Agent.DO, title="Do", description="")
	@MetaField(name = Naming.Agent.SUPERVISOR, value = Naming.Agent.AUTO)
	@RunOnVirtualThread
	PromptMessage getDoPrompt() throws Exception {
		return getPrompt(Naming.Agent.DO);
	}
	
	@McpServer(Naming.AGENT)
	@Prompt(name = Naming.Agent.CHECK, title="Check", description="")
	@MetaField(name = Naming.Agent.SUPERVISOR, value = Naming.Agent.AUTO)
	@RunOnVirtualThread
	PromptMessage getCheckPrompt() throws Exception {
		return getPrompt(Naming.Agent.CHECK);
	}
	
	@McpServer(Naming.AGENT)
	@Prompt(name = Naming.Agent.ACT, title="Action", description="")
	@MetaField(name = Naming.Agent.SUPERVISOR, value = Naming.Agent.AUTO)
	@RunOnVirtualThread
	PromptMessage getActPrompt() throws Exception {
		return getPrompt(Naming.Agent.ACT);
	}
	
	@McpServer(Naming.AGENT)
	@Prompt(name = Naming.Agent.AUTO, title="Auto Pilot", description="")
	@MetaField(name = Naming.Agent.TYPE, value = Naming.Agent.SUPERVISOR)
	@RunOnVirtualThread
	PromptMessage getAutoPrompt() throws Exception {
		return getPrompt(Naming.Agent.AUTO);
	}
}
