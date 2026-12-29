package epf.mcp.gateway.agent.util;

import java.nio.file.Files;
import java.nio.file.Path;
import epf.naming.Naming;
import io.quarkiverse.mcp.server.PromptMessage;

public interface PromptUtil {

	static PromptMessage readPrompt(final String server, final String name) throws Exception {
		return PromptMessage.withAssistantRole(Files.readString(Path.of("", Naming.Agent.Prompt.PROMPT_DIR, server, name + Naming.Agent.Prompt.PROMPT_EXT)));
	}
}
