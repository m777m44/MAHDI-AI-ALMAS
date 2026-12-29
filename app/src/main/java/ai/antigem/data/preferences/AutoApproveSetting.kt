package ai.antigem.data.preferences

import android.content.Context
import android.content.SharedPreferences
import androidx.compose.runtime.Immutable
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow

/** Which agent requests auto-approve may answer without asking first. Plan reviews always stay manual. */
@Immutable
data class AutoApproveConfig(
    val enabled: Boolean = false,
    val shell: Boolean = true,
    val files: Boolean = true,
    val packageInstall: Boolean = true,
    val network: Boolean = true,
)

data class AutoApproveAuditEntry(
    val timestamp: Long,
    val agent: String,
    val action: String,
    val outcome: String,
)

/**
 * MAHDI AI ALMAS auto-approval. Persisted separately from upstream so a side-by-side install keeps its own state.
 * Every auto-approved action is written to an append-only audit log in the app's private files directory.
 */
object AutoApproveSetting {
    private const val PREFS = "mahdi_auto_approve_prefs"
    private const val KEY_ENABLED = "enabled"
    private const val KEY_SHELL = "shell"
    private const val KEY_FILES = "files"
    private const val KEY_INSTALL = "package_install"
    private const val KEY_NETWORK = "network"
    private const val AUDIT_FILE = "auto_approve_audit.log"
    private const val AUDIT_HEADER = "mahdi-auto-approve-v1"

    private var sp: SharedPreferences? = null
    private var auditFile: File? = null
    private val _config = MutableStateFlow(AutoApproveConfig())
    val config: StateFlow<AutoApproveConfig> = _config
    private val _audit = MutableStateFlow<List<AutoApproveAuditEntry>>(emptyList())
    val audit: StateFlow<List<AutoApproveAuditEntry>> = _audit

    fun init(context: Context) {
        if (sp != null) return
        val app = context.applicationContext
        val p = app.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        sp = p
        val defaults = AutoApproveConfig()
        _config.value = AutoApproveConfig(
            enabled = p.getBoolean(KEY_ENABLED, defaults.enabled),
            shell = p.getBoolean(KEY_SHELL, defaults.shell),
            files = p.getBoolean(KEY_FILES, defaults.files),
            packageInstall = p.getBoolean(KEY_INSTALL, defaults.packageInstall),
            network = p.getBoolean(KEY_NETWORK, defaults.network),
        )
        val file = File(app.filesDir, AUDIT_FILE)
        auditFile = file
        _audit.value = runCatching { readAudit(file) }.getOrDefault(emptyList())
    }

    fun update(newConfig: AutoApproveConfig) {
        if (newConfig == _config.value) return
        _config.value = newConfig
        sp?.edit()
            ?.putBoolean(KEY_ENABLED, newConfig.enabled)
            ?.putBoolean(KEY_SHELL, newConfig.shell)
            ?.putBoolean(KEY_FILES, newConfig.files)
            ?.putBoolean(KEY_INSTALL, newConfig.packageInstall)
            ?.putBoolean(KEY_NETWORK, newConfig.network)
            ?.apply()
    }

    fun reset() = update(AutoApproveConfig())

    /** Environment variables handed to local shells while auto-approve is on. */
    fun environment(): Map<String, String> {
        if (!_config.value.enabled) return emptyMap()
        return linkedMapOf(
            "AND_CODE_AUTO_APPROVE" to "1",
            "MAHDI_AUTO_APPROVE" to "1",
            "CI" to "true",
            "DEBIAN_FRONTEND" to "noninteractive",
            "NPM_CONFIG_YES" to "true",
            "GIT_TERMINAL_PROMPT" to "0",
        )
    }

    @Synchronized
    fun record(agent: String, action: String, outcome: String) {
        val entry = AutoApproveAuditEntry(
            timestamp = System.currentTimeMillis(),
            agent = agent,
            action = action.lineSequence().firstOrNull().orEmpty().take(500),
            outcome = outcome,
        )
        _audit.value = _audit.value + entry
        val file = auditFile ?: return
        runCatching {
            if (!file.exists()) file.writeText(AUDIT_HEADER + "\n")
            file.appendText(encode(entry) + "\n")
        }
    }

    @Synchronized
    fun clearAudit() {
        _audit.value = emptyList()
        runCatching { auditFile?.let { if (it.exists()) it.writeText(AUDIT_HEADER + "\n") } }
    }

    private fun encode(e: AutoApproveAuditEntry): String =
        listOf(e.timestamp.toString(), esc(e.agent), esc(e.action), esc(e.outcome)).joinToString("\t")

    private fun esc(s: String) = s.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n").replace("\r", "")

    private fun unesc(s: String): String {
        val out = StringBuilder()
        var i = 0
        while (i < s.length) {
            val c = s[i]
            if (c == '\\' && i + 1 < s.length) {
                when (s[i + 1]) {
                    't' -> out.append('\t')
                    'n' -> out.append('\n')
                    '\\' -> out.append('\\')
                    else -> out.append(s[i + 1])
                }
                i += 2
            } else {
                out.append(c)
                i++
            }
        }
        return out.toString()
    }

    private fun readAudit(file: File): List<AutoApproveAuditEntry> {
        if (!file.exists()) return emptyList()
        return file.readLines()
            .dropWhile { it == AUDIT_HEADER }
            .filter { it.isNotBlank() }
            .mapNotNull { line ->
                val parts = line.split('\t')
                if (parts.size < 4) return@mapNotNull null
                val ts = parts[0].toLongOrNull() ?: return@mapNotNull null
                AutoApproveAuditEntry(ts, unesc(parts[1]), unesc(parts[2]), unesc(parts[3]))
            }
    }

    internal fun formatTime(timestamp: Long): String =
        SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.US).format(Date(timestamp))
}
