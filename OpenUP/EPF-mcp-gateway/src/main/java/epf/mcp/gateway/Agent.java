package epf.mcp.gateway;

import java.nio.file.Files;
import java.nio.file.Path;
import epf.naming.Naming;
import io.quarkiverse.mcp.server.McpServer;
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
	@Prompt(name = Naming.Agent.PLAN)
	@RunOnVirtualThread
	PromptMessage getPlanPrompt() throws Exception {
		return getPrompt(Naming.Agent.PLAN);
	}
	
	@McpServer(Naming.AGENT)
	@Prompt(name = Naming.Agent.DO)
	@RunOnVirtualThread
	PromptMessage getDoPrompt() throws Exception {
		return getPrompt(Naming.Agent.DO);
	}
	
	@McpServer(Naming.AGENT)
	@Prompt(name = Naming.Agent.CHECK)
	@RunOnVirtualThread
	PromptMessage getCheckPrompt() throws Exception {
		return getPrompt(Naming.Agent.CHECK);
	}
	
	@McpServer(Naming.AGENT)
	@Prompt(name = Naming.Agent.ACT)
	@RunOnVirtualThread
	PromptMessage getActPrompt() throws Exception {
		return getPrompt(Naming.Agent.ACT);
	}
	
	@McpServer(Naming.AGENT)
	@Prompt(name = Naming.Agent.AUTO)
	@RunOnVirtualThread
	PromptMessage getAutoPrompt() throws Exception {
		return getPrompt(Naming.Agent.AUTO);
	}
}
