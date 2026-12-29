package ai.antigem.ui.settings.chat

import ai.antigem.data.preferences.AutoApproveSetting
import ai.antigem.i18n.L
import ai.antigem.ui.settings.SettingsSection
import ai.antigem.ui.settings.components.*
import ai.antigem.ui.settings.search.SearchableSetting
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
internal fun AutoApprovePage() {
    val config by AutoApproveSetting.config.collectAsState()
    val audit by AutoApproveSetting.audit.collectAsState()

    SettingsForm {
        part("master", "switch", "autoApprove.master") {
            SettingsCardRow {
                SearchableSetting(
                    SettingsSection.AUTO_APPROVE,
                    L.autoApprove.master,
                    hint = L.autoApprove.masterHint,
                    keywords = "auto approve autoapprove permission command allow shell files network install"
                ) {
                    SettingsSwitch(
                        L.autoApprove.master,
                        config.enabled,
                        { AutoApproveSetting.update(config.copy(enabled = it)) },
                        hint = L.autoApprove.masterHint
                    )
                }
            }
        }
        part("categories", "switch", "autoApprove.shell", "autoApprove.files", "autoApprove.install", "autoApprove.network") {
            SettingsCardRow {
                SearchableSetting(SettingsSection.AUTO_APPROVE, L.autoApprove.shell, hint = L.autoApprove.shellHint, keywords = "bash shell command terminal") {
                    SettingsSwitch(L.autoApprove.shell, config.shell, { AutoApproveSetting.update(config.copy(shell = it)) },
                        enabled = config.enabled, hint = L.autoApprove.shellHint)
                }
                SettingsRule()
                SearchableSetting(SettingsSection.AUTO_APPROVE, L.autoApprove.files, hint = L.autoApprove.filesHint, keywords = "edit write patch file changes") {
                    SettingsSwitch(L.autoApprove.files, config.files, { AutoApproveSetting.update(config.copy(files = it)) },
                        enabled = config.enabled, hint = L.autoApprove.filesHint)
                }
                SettingsRule()
                SearchableSetting(SettingsSection.AUTO_APPROVE, L.autoApprove.install, hint = L.autoApprove.installHint, keywords = "package install apt pkg pip npm adb") {
                    SettingsSwitch(L.autoApprove.install, config.packageInstall, { AutoApproveSetting.update(config.copy(packageInstall = it)) },
                        enabled = config.enabled, hint = L.autoApprove.installHint)
                }
                SettingsRule()
                SearchableSetting(SettingsSection.AUTO_APPROVE, L.autoApprove.network, hint = L.autoApprove.networkHint, keywords = "network web fetch search http url") {
                    SettingsSwitch(L.autoApprove.network, config.network, { AutoApproveSetting.update(config.copy(network = it)) },
                        enabled = config.enabled, hint = L.autoApprove.networkHint)
                }
            }
        }
        part("safety", "info", "autoApprove.safety") {
            SettingsCardRow {
                SearchableSetting(SettingsSection.AUTO_APPROVE, L.autoApprove.safety, hint = L.autoApprove.safetyHint, keywords = "deny list dangerous rm mkfs dd safety") {
                    Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text(L.autoApprove.safety, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Medium)
                        Text(L.autoApprove.safetyHint, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
        }
        part("env", "info", "autoApprove.env", "autoApprove.envHint") {
            SettingsCardRow {
                SearchableSetting(SettingsSection.AUTO_APPROVE, L.autoApprove.env, hint = L.autoApprove.envHint, keywords = "environment variables proot ci debian npm git") {
                    Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text(L.autoApprove.env, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Medium)
                        Text(L.autoApprove.envHint, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        Text(
                            "AND_CODE_AUTO_APPROVE=1 · MAHDI_AUTO_APPROVE=1 · CI=true · DEBIAN_FRONTEND=noninteractive · NPM_CONFIG_YES=true · GIT_TERMINAL_PROMPT=0",
                            style = MaterialTheme.typography.bodySmall,
                            fontFamily = FontFamily.Monospace,
                            fontSize = 11.sp,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
            }
        }
        part("audit", "list", "autoApprove.audit") {
            SettingsCardRow {
                SearchableSetting(SettingsSection.AUTO_APPROVE, L.autoApprove.audit, hint = L.autoApprove.auditHint, keywords = "audit log history approved actions") {
                    Row(
                        Modifier.fillMaxWidth().padding(start = 16.dp, end = 8.dp, top = 8.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text(
                            L.autoApprove.audit + if (audit.isNotEmpty()) " (${audit.size})" else "",
                            style = MaterialTheme.typography.titleSmall,
                            modifier = Modifier.weight(1f)
                        )
                        if (audit.isNotEmpty()) {
                            TextButton(onClick = { AutoApproveSetting.clearAudit() }) { Text(L.autoApprove.clearAudit) }
                        }
                    }
                }
                if (audit.isEmpty()) {
                    Text(
                        L.autoApprove.auditEmpty,
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        modifier = Modifier.padding(horizontal = 16.dp, vertical = 8.dp)
                    )
                } else {
                    Column(
                        Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 4.dp),
                        verticalArrangement = Arrangement.spacedBy(6.dp)
                    ) {
                        for (entry in audit.asReversed()) {
                            Surface(
                                shape = RoundedCornerShape(10.dp),
                                color = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.45f)
                            ) {
                                Column(Modifier.fillMaxWidth().padding(horizontal = 10.dp, vertical = 7.dp)) {
                                    Text(
                                        "${AutoApproveSetting.formatTime(entry.timestamp)} · ${entry.agent.ifBlank { "agent" }} · ${entry.outcome}",
                                        style = MaterialTheme.typography.labelSmall,
                                        color = MaterialTheme.colorScheme.primary
                                    )
                                    Text(
                                        entry.action,
                                        style = MaterialTheme.typography.bodySmall,
                                        fontFamily = FontFamily.Monospace,
                                        maxLines = 4
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
