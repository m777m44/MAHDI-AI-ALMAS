package ai.antigem.ui.agents

import ai.antigem.data.preferences.AutoApproveConfig

/** Categories used to decide whether an agent request may be auto-approved. */
enum class AutoApproveCategory { SHELL, FILES, PACKAGE_INSTALL, NETWORK, OTHER, PLAN }

data class AutoApproveDecision(val eligible: Boolean, val category: AutoApproveCategory, val deniedBySafety: Boolean = false)

private val shellNames = setOf(
    "bash", "sh", "zsh", "pwsh", "powershell", "shell", "terminal", "command", "commandexecution",
    "execcommandapproval", "item/commandexecution/requestapproval", "run_command", "run_command",
    "run_terminal_cmd", "execute_command", "terminal_execute"
)

private val fileNames = setOf(
    "edit", "write", "multiedit", "notebookedit", "apply_patch", "applypatch", "edit_file", "write_file",
    "create_file", "delete_file", "move_file", "str_replace", "replace_in_file", "patch", "filechange",
    "item/filechange/requestapproval", "applypatchapproval", "notebook_edit", "edit_notebook"
)

private val networkNames = setOf(
    "webfetch", "websearch", "web_fetch", "web_search", "read_url", "fetch", "browser", "http", "curl", "wget"
)

private val installPattern = Regex(
    """\b(?:pkg|apt|apt-get|dpkg|pip|pip3|npm|yarn|pnpm|gem|cargo|go|flatpak|snap|pm|adb|apk)\b[^\n;|&]*\binstall\b""",
    RegexOption.IGNORE_CASE
)

private val safetyDenyList = listOf(
    // rm -rf /, rm -fr /*, rm -rf ~, rm -rf $HOME, rm -rf /system, rm -rf /data
    Regex("""(?:^|[;&|]\s*)rm\s+(?:-[a-zA-Z]*[rf][a-zA-Z]*\s+|--recursive\s+|--force\s+)+(?:/|/\*|~|\${'$'}HOME|/root|/system|/data)(?:\s|$|/)"""),
    // filesystem creation / wipe
    Regex("""\bmkfs(?:\.[a-z0-9]+)?\b""", RegexOption.IGNORE_CASE),
    // raw block device writes
    Regex("""\bdd\b[^\n]*\bof=/dev/""", RegexOption.IGNORE_CASE),
    Regex(""">\s*/dev/(?:sd|block|mmcblk|disk)"""),
    // fork bomb
    Regex(""":\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;\s*:"""),
)

private fun normalized(s: String?): String = s.orEmpty().trim().lowercase()

/** First command line shown in the approval preview (without the "$ " prompt). */
internal fun approvalCommandText(item: ApprovalItem): String =
    item.preview.orEmpty().lineSequence()
        .map { it.trim().removePrefix("$").trim() }
        .firstOrNull { it.isNotBlank() }
        .orEmpty()

internal fun isDangerousCommand(command: String): Boolean {
    if (command.isBlank()) return false
    return safetyDenyList.any { it.containsMatchIn(command) }
}

fun classifyApproval(item: ApprovalItem): AutoApproveCategory {
    if (item.markdown != null || item.secondary.isNotEmpty()) return AutoApproveCategory.PLAN
    val sub = normalized(item.subtitle)
    val title = normalized(item.title)
    val preview = item.preview.orEmpty()
    val command = approvalCommandText(item)
    val haystack = "$sub\n$title\n$command\n${item.target.orEmpty()}".lowercase()

    if (installPattern.containsMatchIn(command) || installPattern.containsMatchIn(haystack)) return AutoApproveCategory.PACKAGE_INSTALL
    if (sub in shellNames || sub.startsWith("commandexecution") || sub.contains("requestapproval") && sub.contains("command") ||
        preview.trimStart().startsWith("$") || title.contains("run a command") || title.contains("run command") ||
        title.contains("terminal") || title.contains("shell") || title.contains("execute")) {
        return AutoApproveCategory.SHELL
    }
    if (sub in networkNames || sub.contains("webfetch") || sub.contains("websearch") || sub.contains("network") ||
        title.contains("network") || title.contains("web page") || title.contains("search the web") || title.contains("fetch")) {
        return AutoApproveCategory.NETWORK
    }
    if (sub in fileNames || sub.contains("edit") || sub.contains("write") || sub.contains("patch") || sub.contains("file") ||
        title.contains("edit") || title.contains("write") || title.contains("create a file") || title.contains("change files") ||
        title.contains("patch")) {
        return AutoApproveCategory.FILES
    }
    return AutoApproveCategory.OTHER
}

fun decideAutoApprove(item: ApprovalItem, config: AutoApproveConfig): AutoApproveDecision {
    if (!config.enabled) return AutoApproveDecision(false, AutoApproveCategory.PLAN)
    val category = classifyApproval(item)
    if (category == AutoApproveCategory.PLAN) return AutoApproveDecision(false, category)
    if (category == AutoApproveCategory.SHELL || category == AutoApproveCategory.OTHER) {
        if (isDangerousCommand(approvalCommandText(item))) {
            return AutoApproveDecision(false, category, deniedBySafety = true)
        }
    }
    val allowed = when (category) {
        AutoApproveCategory.SHELL -> config.shell
        AutoApproveCategory.FILES -> config.files
        AutoApproveCategory.PACKAGE_INSTALL -> config.packageInstall
        AutoApproveCategory.NETWORK -> config.network
        AutoApproveCategory.OTHER -> true
        AutoApproveCategory.PLAN -> false
    }
    return AutoApproveDecision(allowed, category)
}
