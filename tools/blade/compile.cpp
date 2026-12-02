#include "effect_parser.hpp"
#include "effect_codegen.hpp"
#include "effect_preprocessor.hpp"
#include <iostream>
#include <fstream>
#include <memory>
int main(int argc,char**argv){
 reshadefx::preprocessor pp;
 pp.add_macro_definition("BUFFER_COLOR_SPACE","1");
 pp.add_macro_definition("BUFFER_RCP_WIDTH",argc==5?"(1.0/"+std::string(argv[3])+")":"(1.0/1280)");
 pp.add_macro_definition("BUFFER_RCP_HEIGHT",argc==5?"(1.0/"+std::string(argv[4])+")":"(1.0/800)");
 if(!pp.append_file(argv[1])){std::cerr<<pp.errors();return 1;}
 std::unique_ptr<reshadefx::codegen> c(reshadefx::create_codegen_spirv(true,true,false,false));
 reshadefx::parser p;p.parse(pp.output(),c.get());if(!p.errors().empty()){std::cerr<<p.errors();return 1;}
 reshadefx::module m;c->write_result(m);
 std::ofstream(argv[2],std::ios::binary).write((const char*)m.code.data(),m.code.size());
}
