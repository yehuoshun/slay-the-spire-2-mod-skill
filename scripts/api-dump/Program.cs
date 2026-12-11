using System.Collections.Immutable;
using System.Reflection.Metadata;
using System.Reflection.PortableExecutable;
using System.Text.Json;

// usage: ApiDump <dll> [--out <sets.json>] [typeNameFilter] [memberFilter]
//
// 两种输出：
//   1) 不给 --out：给人看/给 grep 用的清单
//        TYPE Full.Namespace.TypeName
//          M MethodName(ParamType, ...) : ReturnType
//          F FieldName
//          P PropertyName
//   2) 给 --out：写出 scripts/doc-api-check.py 需要的 API 名单
//        {"classes": ["Foo", ...], "methods": ["Bar", "Baz", ...]}
//      类名取短名（最后一段），方法名同时收录 get_X / set_X 的 X。
var dll = args[0];
string? outPath = null;
var filters = new List<string>();
for (var i = 1; i < args.Length; i++)
{
    if (args[i] == "--out" && i + 1 < args.Length) outPath = args[++i];
    else filters.Add(args[i]);
}
var typeFilter = filters.Count > 0 ? filters[0] : "";
var memberFilter = filters.Count > 1 ? filters[1] : "";

using var fs = File.OpenRead(dll);
using var pe = new PEReader(fs);
var md = pe.GetMetadataReader();

string TypeName(TypeDefinitionHandle h)
{
    var td = md.GetTypeDefinition(h);
    var name = md.GetString(td.Name);
    var ns = md.GetString(td.Namespace);
    var decl = td.GetDeclaringType();
    if (!decl.IsNil) return TypeName(decl) + "+" + name;
    return string.IsNullOrEmpty(ns) ? name : ns + "." + name;
}

string Sig(MethodDefinitionHandle h)
{
    var m = md.GetMethodDefinition(h);
    var name = md.GetString(m.Name);
    try
    {
        var sig = m.DecodeSignature(new TypeProvider(md), null);
        return name + "(" + string.Join(", ", sig.ParameterTypes) + ") : " + sig.ReturnType;
    }
    catch
    {
        return name + "(?)";
    }
}

var classes = new SortedSet<string>(StringComparer.Ordinal);
var methods = new SortedSet<string>(StringComparer.Ordinal);

foreach (var th in md.TypeDefinitions)
{
    var full = TypeName(th);
    if (!full.Contains(typeFilter, StringComparison.OrdinalIgnoreCase)) continue;
    classes.Add(full.Split('+')[^1].Split('.').Last());
    if (outPath == null) Console.WriteLine("TYPE " + full);
    var td = md.GetTypeDefinition(th);
    foreach (var mh in td.GetMethods())
    {
        var text = Sig(mh);
        var mname = text[..text.IndexOf('(')];
        methods.Add(mname);
        if (mname.StartsWith("get_", StringComparison.Ordinal)) methods.Add(mname[4..]);
        else if (mname.StartsWith("set_", StringComparison.Ordinal)) methods.Add(mname[4..]);
        if (memberFilter.Length > 0 && !text.Contains(memberFilter, StringComparison.OrdinalIgnoreCase)) continue;
        if (outPath == null) Console.WriteLine("  M " + text);
    }
    foreach (var fh in td.GetFields())
    {
        var f = md.GetFieldDefinition(fh);
        var fname = md.GetString(f.Name);
        if (memberFilter.Length > 0 && !fname.Contains(memberFilter, StringComparison.OrdinalIgnoreCase)) continue;
        if (outPath == null) Console.WriteLine("  F " + fname);
    }
    foreach (var ph in td.GetProperties())
    {
        var p = md.GetPropertyDefinition(ph);
        var pname = md.GetString(p.Name);
        methods.Add(pname);
        if (memberFilter.Length > 0 && !pname.Contains(memberFilter, StringComparison.OrdinalIgnoreCase)) continue;
        if (outPath == null) Console.WriteLine("  P " + pname);
    }
}

if (outPath != null)
{
    var dir = Path.GetDirectoryName(Path.GetFullPath(outPath));
    if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
    using var stream = File.Create(outPath);
    using var writer = new Utf8JsonWriter(stream, new JsonWriterOptions { Indented = true });
    writer.WriteStartObject();
    writer.WriteStartArray("classes");
    foreach (var c in classes) writer.WriteStringValue(c);
    writer.WriteEndArray();
    writer.WriteStartArray("methods");
    foreach (var m in methods) writer.WriteStringValue(m);
    writer.WriteEndArray();
    writer.WriteEndObject();
    Console.Error.WriteLine($"wrote {outPath}: {classes.Count} classes, {methods.Count} methods");
}

sealed class TypeProvider(MetadataReader md) : ISignatureTypeProvider<string, object?>
{
    public string GetPrimitiveType(PrimitiveTypeCode typeCode) => typeCode.ToString();

    public string GetTypeFromDefinition(MetadataReader reader, TypeDefinitionHandle handle, byte rawTypeKind)
        => Name(reader.GetTypeDefinition(handle).Namespace, reader.GetTypeDefinition(handle).Name);

    public string GetTypeFromReference(MetadataReader reader, TypeReferenceHandle handle, byte rawTypeKind)
    {
        var tr = reader.GetTypeReference(handle);
        return Name(tr.Namespace, tr.Name);
    }

    public string GetTypeFromSpecification(MetadataReader reader, object? genericContext,
        TypeSpecificationHandle handle, byte rawTypeKind)
        => reader.GetTypeSpecification(handle).DecodeSignature(this, genericContext);

    public string GetSZArrayType(string elementType) => elementType + "[]";
    public string GetArrayType(string elementType, ArrayShape shape) => elementType + "[,]";
    public string GetByReferenceType(string elementType) => "ref " + elementType;
    public string GetFunctionPointerType(MethodSignature<string> signature) => "fnptr";
    public string GetGenericInstantiation(string genericType, ImmutableArray<string> genericArguments)
        => genericType + "<" + string.Join(", ", genericArguments) + ">";
    public string GetGenericMethodParameter(object? genericContext, int index) => "!!" + index;
    public string GetGenericTypeParameter(object? genericContext, int index) => "!" + index;
    public string GetModifiedType(string modifier, string unmodifiedType, bool isRequired) => unmodifiedType;
    public string GetPinnedType(string elementType) => elementType;
    public string GetPointerType(string elementType) => elementType + "*";

    private string Name(StringHandle ns, StringHandle name)
    {
        var n = md.GetString(name);
        var s = md.GetString(ns);
        return string.IsNullOrEmpty(s) ? n : s + "." + n;
    }
}
