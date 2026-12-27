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
	@Prompt(name = Naming.Agent.PLAN, title="Plan", description="Takes a high-level goal and breaks it down into a structured, actionable checklist (The Plan), while simultaneously defining a set of success criteria (The Rubric) used for later verification.")
	@MetaField(name = Naming.Agent.SUPERVISOR, value = Naming.Agent.AUTO)
	@RunOnVirtualThread
	PromptMessage getPlanPrompt() throws Exception {
		return getPrompt(Naming.Agent.PLAN);
	}
	
	@McpServer(Naming.AGENT)
	@Prompt(name = Naming.Agent.DO, title="Do", description="Carries out the sub-tasks defined in the plan, utilizing the available backend tools (e.g., file operations, code execution). It provides continuous status reports of its actions.")
	@MetaField(name = Naming.Agent.SUPERVISOR, value = Naming.Agent.AUTO)
	@RunOnVirtualThread
	PromptMessage getDoPrompt() throws Exception {
		return getPrompt(Naming.Agent.DO);
	}
	
	@McpServer(Naming.AGENT)
	@Prompt(name = Naming.Agent.CHECK, title="Check", description="Acts as a quality gate. It compares the execution results from the EPFDoAgent against the success criteria (The Rubric) provided by the EPFPlanAgent, reporting exactly how well the goals were met.")
	@MetaField(name = Naming.Agent.SUPERVISOR, value = Naming.Agent.AUTO)
	@RunOnVirtualThread
	PromptMessage getCheckPrompt() throws Exception {
		return getPrompt(Naming.Agent.CHECK);
	}
	
	@McpServer(Naming.AGENT)
	@Prompt(name = Naming.Agent.ACT, title="Action", description="The ultimate decision-maker. Based on the structured feedback from the EPFCheckAgent, it decides the next step: CONTINUE (Success), RE-DO (Attempt the same plan again), or RE-PLAN (The plan was flawed, restart the cycle).")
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
